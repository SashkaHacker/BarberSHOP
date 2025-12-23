from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import BookingConfirmForm, BookingDateForm, MasterSelectForm, ServiceSelectForm
from .models import Appointment, Master, Service
from .services import create_appointment, generate_available_slots, get_upcoming_appointment_for_user


def master_list(request):
    masters = Master.objects.filter(is_active=True)
    return render(request, "booking/masters.html", {"masters": masters})


def service_list(request):
    services = Service.objects.filter(is_active=True)
    return render(request, "booking/services.html", {"services": services})


@login_required
def cabinet(request):
    upcoming = get_upcoming_appointment_for_user(request.user)
    history_qs = Appointment.objects.filter(user=request.user).order_by("-start_at")
    history = history_qs.exclude(status=Appointment.STATUS_SCHEDULED, start_at__gte=timezone.now())
    return render(
        request,
        "booking/cabinet.html",
        {
            "upcoming": upcoming,
            "history": history,
        },
    )


@require_POST
@login_required
def cancel_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, pk=appointment_id, user=request.user)
    if appointment.status != Appointment.STATUS_SCHEDULED:
        messages.info(request, "Эту запись нельзя отменить.")
    else:
        appointment.status = Appointment.STATUS_CANCELLED
        appointment.save(update_fields=["status"])
        messages.success(request, "Запись отменена.")
    return redirect(request.META.get("HTTP_REFERER") or reverse("booking:cabinet"))


def select_master(request):
    initial = {}
    selected_master = request.GET.get("master_id")
    selected_service = request.GET.get("service_id") or request.POST.get("service_id")
    selected_service_obj = None
    if selected_service:
        selected_service_obj = Service.objects.filter(pk=selected_service, is_active=True).first()
    if selected_master:
        initial["master"] = selected_master
    if request.method == "POST":
        form = MasterSelectForm(request.POST)
        if form.is_valid():
            master = form.cleaned_data["master"]
            redirect_url = f"{reverse('booking:select_service')}?master_id={master.id}"
            if selected_service:
                redirect_url += f"&service_id={selected_service}"
            return redirect(redirect_url)
    else:
        form = MasterSelectForm(initial=initial)
    return render(
        request,
        "booking/select_master.html",
        {"form": form, "selected_service": selected_service_obj, "selected_service_id": selected_service},
    )


def select_service(request):
    master_id = request.GET.get("master_id")
    if not master_id:
        messages.error(request, "Сначала выберите мастера.")
        return redirect("booking:select_master")
    master = get_object_or_404(Master, pk=master_id, is_active=True)

    initial = {}
    selected_service = request.GET.get("service_id")
    if selected_service:
        initial["service"] = selected_service

    if request.method == "POST":
        form = ServiceSelectForm(request.POST)
        if form.is_valid():
            service = form.cleaned_data["service"]
            return redirect(
                f"{reverse('booking:available_slots')}?master_id={master.id}&service_id={service.id}"
            )
    else:
        form = ServiceSelectForm(initial=initial)
    return render(request, "booking/select_service.html", {"form": form, "master": master})


def available_slots(request):
    master_id = request.GET.get("master_id")
    service_id = request.GET.get("service_id")
    if not master_id or not service_id:
        messages.error(request, "Выберите мастера и услугу.")
        return redirect("booking:select_master")

    master = get_object_or_404(Master, pk=master_id, is_active=True)
    service = get_object_or_404(Service, pk=service_id, is_active=True)

    date_str = request.GET.get("date")
    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else timezone.localdate()
    except ValueError:
        target_date = timezone.localdate()

    date_form = BookingDateForm(initial={"date": target_date})
    slots, working_hours = generate_available_slots(master, service, target_date)
    return render(
        request,
        "booking/available_slots.html",
        {
            "master": master,
            "service": service,
            "slots": slots,
            "working_hours": working_hours,
            "date_form": date_form,
            "target_date": target_date,
        },
    )


@login_required
@require_POST
def confirm_booking(request):
    form = BookingConfirmForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Некорректные данные бронирования.")
        return redirect("booking:select_master")

    master = get_object_or_404(Master, pk=form.cleaned_data["master_id"], is_active=True)
    service = get_object_or_404(Service, pk=form.cleaned_data["service_id"], is_active=True)
    slot = form.cleaned_data["slot"]

    try:
        create_appointment(request.user, master, service, slot)
    except ValidationError as exc:
        error_message = exc.messages[0] if hasattr(exc, "messages") else str(exc)
        messages.error(request, error_message)
        slot_date = slot.date().isoformat() if isinstance(slot, datetime) else timezone.localdate().isoformat()
        return redirect(
            f"{reverse('booking:available_slots')}?master_id={master.id}&service_id={service.id}&date={slot_date}"
        )

    messages.success(request, "Запись успешно создана!")
    return redirect("booking:cabinet")
