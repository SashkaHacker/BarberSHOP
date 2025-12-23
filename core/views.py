from django.shortcuts import render

from booking.services import get_upcoming_appointment_for_user

from .models import Location


def home(request):
    locations = Location.objects.filter(is_active=True)
    upcoming = get_upcoming_appointment_for_user(request.user)
    return render(request, "core/home.html", {"locations": locations, "upcoming": upcoming})
