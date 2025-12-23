from django import forms

from .models import Master, Service


class MasterSelectForm(forms.Form):
    master = forms.ModelChoiceField(
        queryset=Master.objects.filter(is_active=True),
        label="Выберите мастера",
        widget=forms.RadioSelect,
        empty_label=None,
    )


class ServiceSelectForm(forms.Form):
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(is_active=True),
        label="Выберите услугу",
        widget=forms.RadioSelect,
        empty_label=None,
    )


class BookingDateForm(forms.Form):
    date = forms.DateField(
        label="Дата",
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
    )


class BookingConfirmForm(forms.Form):
    master_id = forms.IntegerField(widget=forms.HiddenInput)
    service_id = forms.IntegerField(widget=forms.HiddenInput)
    slot = forms.DateTimeField(
        widget=forms.HiddenInput,
        input_formats=["%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
    )
