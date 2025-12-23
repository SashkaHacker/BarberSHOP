from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import UserRegisterForm


class RussianLoginView(LoginView):
    template_name = "users/login.html"

    def get_success_url(self):
        return reverse_lazy("booking:cabinet")


def register(request):
    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Регистрация прошла успешно!")
            return redirect("booking:cabinet")
        messages.error(request, "Проверьте форму: есть ошибки.")
    else:
        form = UserRegisterForm()
    return render(request, "users/register.html", {"form": form})
