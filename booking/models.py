from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.models import Location


class Master(models.Model):
    name = models.CharField(max_length=255)
    photo = models.ImageField(upload_to="masters/", blank=True, null=True)
    experience_years = models.PositiveIntegerField(default=0)
    bio = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Мастер"
        verbose_name_plural = "Мастера"

    def __str__(self) -> str:
        return self.name


class Service(models.Model):
    title = models.CharField(max_length=255)
    duration_minutes = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"
        ordering = ("title",)

    def __str__(self) -> str:
        return self.title


class MasterWorkingHours(models.Model):
    WEEKDAY_CHOICES = [
        (0, "Понедельник"),
        (1, "Вторник"),
        (2, "Среда"),
        (3, "Четверг"),
        (4, "Пятница"),
        (5, "Суббота"),
        (6, "Воскресенье"),
    ]

    master = models.ForeignKey(Master, on_delete=models.CASCADE, related_name="working_hours")
    weekday = models.PositiveSmallIntegerField(choices=WEEKDAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_step_minutes = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "График мастера"
        verbose_name_plural = "Графики мастеров"
        unique_together = ("master", "weekday")
        ordering = ("master", "weekday")

    def __str__(self) -> str:
        return f"{self.master} - {self.get_weekday_display()}"

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError("Время начала должно быть раньше времени окончания.")
        if self.slot_step_minutes <= 0:
            raise ValidationError("Шаг слотов должен быть больше нуля.")


class Appointment(models.Model):
    STATUS_SCHEDULED = "scheduled"
    STATUS_CANCELLED = "cancelled"
    STATUS_COMPLETED = "completed"
    STATUS_CHOICES = [
        (STATUS_SCHEDULED, "Запланирована"),
        (STATUS_CANCELLED, "Отменена"),
        (STATUS_COMPLETED, "Завершена"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="appointments")
    master = models.ForeignKey(Master, on_delete=models.CASCADE, related_name="appointments")
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="appointments")
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="appointments")
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SCHEDULED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Запись"
        verbose_name_plural = "Записи"
        ordering = ("-start_at",)
        indexes = [
            models.Index(fields=["master", "start_at"]),
            models.Index(fields=["user", "start_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.user} - {self.master} - {self.start_at}"

    def clean(self):
        if self.end_at <= self.start_at:
            raise ValidationError("Время окончания должно быть после начала.")

        if self.status == self.STATUS_SCHEDULED:
            overlap_qs = Appointment.objects.filter(
                master=self.master,
                status=self.STATUS_SCHEDULED,
                start_at__lt=self.end_at,
                end_at__gt=self.start_at,
            ).exclude(pk=self.pk)
            if overlap_qs.exists():
                raise ValidationError("Это время уже занято. Пожалуйста, выберите другое.")

            upcoming_exists = Appointment.objects.filter(
                user=self.user,
                status=self.STATUS_SCHEDULED,
                start_at__gte=timezone.now(),
            ).exclude(pk=self.pk)
            if upcoming_exists.exists():
                raise ValidationError("У вас уже есть активная запись. Отмените её перед созданием новой.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def duration(self):
        return self.end_at - self.start_at

    def mark_completed_if_past(self):
        if self.status == self.STATUS_SCHEDULED and self.end_at < timezone.now():
            self.status = self.STATUS_COMPLETED
            self.save(update_fields=["status"])
