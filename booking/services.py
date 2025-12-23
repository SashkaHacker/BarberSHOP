from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.models import Location

from .models import Appointment, Master, MasterWorkingHours, Service


def generate_available_slots(master: Master, service: Service, target_date):
    """Return available datetime slots for master and service on the given date."""
    working_hours = MasterWorkingHours.objects.filter(
        master=master, weekday=target_date.weekday(), is_active=True
    ).first()
    if not working_hours:
        return [], None

    tz = timezone.get_current_timezone()
    start_dt = datetime.combine(target_date, working_hours.start_time)
    end_dt = datetime.combine(target_date, working_hours.end_time)
    if timezone.is_naive(start_dt):
        start_dt = timezone.make_aware(start_dt, tz)
        end_dt = timezone.make_aware(end_dt, tz)

    existing = Appointment.objects.filter(
        master=master,
        status=Appointment.STATUS_SCHEDULED,
        start_at__date=target_date,
    )
    slots = []
    current = start_dt
    step = timedelta(minutes=working_hours.slot_step_minutes)
    service_delta = timedelta(minutes=service.duration_minutes)

    while current + service_delta <= end_dt:
        slot_end = current + service_delta
        conflict = existing.filter(start_at__lt=slot_end, end_at__gt=current).exists()
        if not conflict:
            slots.append(current)
        current += step

    return slots, working_hours


def get_upcoming_appointment_for_user(user):
    if not user.is_authenticated:
        return None
    return (
        Appointment.objects.filter(
            user=user,
            status=Appointment.STATUS_SCHEDULED,
            start_at__gte=timezone.now(),
        )
        .order_by("start_at")
        .first()
    )


def create_appointment(user, master: Master, service: Service, start_at: datetime, location: Location | None = None):
    if timezone.is_naive(start_at):
        start_at = timezone.make_aware(start_at, timezone.get_current_timezone())
    end_at = start_at + timedelta(minutes=service.duration_minutes)
    location = location or Location.objects.filter(is_active=True).first()
    if not location:
        raise ValidationError("Нет активных локаций для записи.")

    with transaction.atomic():
        existing_user = (
            Appointment.objects.select_for_update()
            .filter(user=user, status=Appointment.STATUS_SCHEDULED, start_at__gte=timezone.now())
            .exists()
        )
        if existing_user:
            raise ValidationError("У вас уже есть активная запись. Отмените её перед созданием новой.")

        conflict = (
            Appointment.objects.select_for_update()
            .filter(
                master=master,
                status=Appointment.STATUS_SCHEDULED,
                start_at__lt=end_at,
                end_at__gt=start_at,
            )
            .exists()
        )
        if conflict:
            raise ValidationError("Это время уже занято. Пожалуйста, выберите другое.")

        appointment = Appointment.objects.create(
            user=user,
            master=master,
            service=service,
            location=location,
            start_at=start_at,
            end_at=end_at,
            status=Appointment.STATUS_SCHEDULED,
        )

    return appointment
