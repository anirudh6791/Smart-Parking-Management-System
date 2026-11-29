
from django.core.management.base import BaseCommand
from parking.models import ParkingSlot

SLOTS = [
    ("P101", "Ground Floor", "car", 30),
    ("P102", "Ground Floor", "car", 30),
    ("P103", "Ground Floor", "bike", 15),
    ("P104", "First Floor", "car", 30),
    ("P105", "First Floor", "bike", 15),
    ("P106", "First Floor", "car", 30),
]


class Command(BaseCommand):
    help = "Create the default parking slots"

    def handle(self, *args, **options):
        for slot_id, floor, vtype, rate in SLOTS:
            ParkingSlot.objects.get_or_create(
                slot_id=slot_id,
                defaults={
                    "floor": floor,
                    "vehicle_type": vtype,
                    "hourly_rate": rate,
                },
            )

        self.stdout.write(self.style.SUCCESS("Parking slots loaded."))

