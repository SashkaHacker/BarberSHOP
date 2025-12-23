from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import RussianLoginView, register

app_name = "users"

urlpatterns = [
    path("login/", RussianLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(next_page="/"), name="logout"),
    path("register/", register, name="register"),
]
