from datetime import time
from decimal import Decimal
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw

from booking.models import Master, MasterWorkingHours, Service
from core.models import Location


def create_placeholder_image(text: str, width: int = 400, height: int = 300):
    img = Image.new("RGB", (width, height), color="#eaeaea")
    draw = ImageDraw.Draw(img)
    draw.text((20, height // 2 - 10), text, fill="#2d3436")
    buffer = BytesIO()
    img.save(buffer, format="JPEG")
    buffer.seek(0)
    filename = f"{text.lower().replace(' ', '_')}.jpg"
    return ContentFile(buffer.getvalue(), name=filename)


class Command(BaseCommand):
    help = "Создает демонстрационные данные для барбершопа"

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Создаем локации...")
        locations = [
            {"title": "Barber Street", "address": "Москва, ул. Примерная, 10", "phone": "+7 (495) 111-22-33"},
            {"title": "Barber Loft", "address": "Москва, ул. Центральная, 5", "phone": "+7 (495) 222-33-44"},
        ]
        location_objects = []
        for data in locations:
            loc, _ = Location.objects.get_or_create(title=data["title"], defaults=data)
            location_objects.append(loc)

        self.stdout.write("Создаем услуги...")
        services_data = [
            ("Мужская стрижка", 45, Decimal("1800.00"), "Классическая стрижка с консультацией"),
            ("Укладка", 30, Decimal("800.00"), "Финишная укладка с подбором средств"),
            ("Стрижка бороды", 30, Decimal("900.00"), "Оформление бороды и усов"),
            ("Опасное бритье", 40, Decimal("1200.00"), "Гладкое бритье горячим полотенцем"),
            ("Комплекс: стрижка + борода", 75, Decimal("2500.00"), "Полный уход за волосами и бородой"),
            ("Окрашивание", 60, Decimal("2200.00"), "Подбор оттенка и окрашивание"),
            ("Детская стрижка", 30, Decimal("1000.00"), "Аккуратная стрижка для детей"),
            ("Стрижка машинкой", 20, Decimal("700.00"), "Быстрая стрижка одной насадкой"),
        ]
        service_objects = []
        for title, duration, price, description in services_data:
            service, _ = Service.objects.get_or_create(
                title=title,
                defaults={
                    "duration_minutes": duration,
                    "price": price,
                    "description": description,
                    "is_active": True,
                },
            )
            service_objects.append(service)

        self.stdout.write("Создаем мастеров...")
        masters_data = [
            ("Иван Петров", 5, "Специалист по мужским стрижкам и классическим образам."),
            ("Алексей Смирнов", 8, "Любит сложные формы и современные техники."),
            ("Дмитрий Иванов", 6, "Эксперт по бороде и опасному бритью."),
            ("Сергей Волков", 4, "Работает в стиле минимализма, ценит чистые линии."),
            ("Максим Орлов", 7, "Предлагает персональные рекомендации по уходу."),
            ("Михаил Соколов", 3, "Внимателен к деталям и пожеланиям клиента."),
        ]
        masters = []
        for name, exp, bio in masters_data:
            placeholder = create_placeholder_image(name.split()[0])
            master, _ = Master.objects.get_or_create(
                name=name,
                defaults={
                    "experience_years": exp,
                    "bio": bio,
                    "photo": placeholder,
                    "is_active": True,
                },
            )
            masters.append(master)

        self.stdout.write("Создаем графики мастеров...")
        MasterWorkingHours.objects.all().delete()
        for master in masters:
            for weekday in range(0, 6):  # Пн-Сб
                MasterWorkingHours.objects.create(
                    master=master,
                    weekday=weekday,
                    start_time=time(10, 0),
                    end_time=time(19, 0),
                    slot_step_minutes=30,
                    is_active=True,
                )

        self.stdout.write(self.style.SUCCESS("Демо-данные успешно созданы."))
