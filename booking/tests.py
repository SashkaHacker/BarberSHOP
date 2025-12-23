from datetime import datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from core.models import Location

from .models import Appointment, Master, MasterWorkingHours, Service
from .services import create_appointment, generate_available_slots


class SlotServiceTests(TestCase):
    def setUp(self):
        self.location = Location.objects.create(title="Тест", address="Адрес 1")
        self.master = Master.objects.create(name="Мастер", experience_years=5, is_active=True)
        self.service = Service.objects.create(title="Услуга", duration_minutes=30, price=1000, is_active=True)
        MasterWorkingHours.objects.create(
            master=self.master,
            weekday=timezone.localdate().weekday(),
            start_time=time(10, 0),
            end_time=time(11, 0),
            slot_step_minutes=30,
            is_active=True,
        )
        self.user1 = User.objects.create_user(username="user1", password="pass")
        self.user2 = User.objects.create_user(username="user2", password="pass")

    def test_generate_slots_excludes_overlaps(self):
        target_date = timezone.localdate()
        start_at = timezone.make_aware(datetime.combine(target_date, time(10, 0)))
        Appointment.objects.create(
            user=self.user1,
            master=self.master,
            service=self.service,
            location=self.location,
            start_at=start_at,
            end_at=start_at + timedelta(minutes=30),
            status=Appointment.STATUS_SCHEDULED,
        )

        slots, _ = generate_available_slots(self.master, self.service, target_date)
        self.assertEqual(len(slots), 1)
        self.assertEqual(slots[0].hour, 10)
        self.assertEqual(slots[0].minute, 30)

    def test_create_appointment_prevents_conflicts(self):
        target_date = timezone.localdate()
        slot = timezone.make_aware(datetime.combine(target_date, time(10, 0)))
        create_appointment(self.user1, self.master, self.service, slot, location=self.location)

        with self.assertRaises(ValidationError):
            create_appointment(self.user2, self.master, self.service, slot, location=self.location)
