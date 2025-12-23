from django.urls import path

from . import views

app_name = "booking"

urlpatterns = [
    path("masters/", views.master_list, name="masters"),
    path("services/", views.service_list, name="services"),
    path("cabinet/", views.cabinet, name="cabinet"),
    path("cabinet/appointments/<int:appointment_id>/cancel/", views.cancel_appointment, name="cancel_appointment"),
    path("booking/master/", views.select_master, name="select_master"),
    path("booking/service/", views.select_service, name="select_service"),
    path("booking/slots/", views.available_slots, name="available_slots"),
    path("booking/confirm/", views.confirm_booking, name="confirm_booking"),
]
