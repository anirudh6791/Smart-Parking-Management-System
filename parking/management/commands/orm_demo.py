"""
Demonstrates CRUD operations using the Django ORM.
Run:  python manage.py orm_demo

It uses a temporary demo slot (DEMO1) and removes everything at the end,
so your real data is not changed.
"""
from datetime import date, time

from django.core.management.base import BaseCommand
from django.db.models import Count, Sum

from parking.models import Booking, ParkingSlot


class Command(BaseCommand):
    help = "Demonstrate Create, Read, Update and Delete using Django ORM"

    def heading(self, text):
        self.stdout.write(self.style.MIGRATE_HEADING(f"\n=== {text} ==="))

    def handle(self, *args, **options):
        # ---------------- CREATE ----------------
        self.heading("CREATE")

        # Method 1: objects.create()
        slot = ParkingSlot.objects.create(
            slot_id="DEMO1", floor="Demo Floor", vehicle_type="car", hourly_rate=30
        )
        print("Created slot:", slot)

        # Method 2: create an instance, then save()
        b1 = Booking(
            name="Ravi Kumar", email="ravi@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=slot,
            date=date.today(), time=time(10, 0), duration=2,
        )
        b1.save()
        print("Created booking (save):", b1, "| total = ₹", b1.total_amount)

        # Method 3: bulk_create() (note: bulk_create does NOT call save(),
        # so total_amount must be set manually)
        Booking.objects.bulk_create([
            Booking(name="Anita Rao", email="anita@example.com", phone="9123456780",
                    vehicle_number="KA02CD5678", vehicle_type="car", slot=slot,
                    date=date.today(), time=time(12, 0), duration=1, total_amount=30),
            Booking(name="Suresh B", email="suresh@example.com", phone="9988776655",
                    vehicle_number="KA03EF9012", vehicle_type="car", slot=slot,
                    date=date.today(), time=time(15, 0), duration=3, total_amount=90),
        ])
        print("Bulk created 2 more bookings.")

        # ---------------- READ ----------------
        self.heading("READ")

        print("All demo bookings   :", list(Booking.objects.filter(slot=slot)))
        print("get() by id         :", Booking.objects.get(pk=b1.pk))
        print("filter(duration__gte=2):",
              list(Booking.objects.filter(slot=slot, duration__gte=2)))
        print("exclude(duration=1) :",
              list(Booking.objects.filter(slot=slot).exclude(duration=1)))
        print("name contains 'an'  :",
              list(Booking.objects.filter(slot=slot, name__icontains="an")))
        print("order_by(-duration) :",
              list(Booking.objects.filter(slot=slot).order_by("-duration")))
        print("first() / last()    :",
              Booking.objects.filter(slot=slot).first(),
              "/", Booking.objects.filter(slot=slot).last())
        print("count()             :", Booking.objects.filter(slot=slot).count())
        print("exists()            :", Booking.objects.filter(slot=slot).exists())
        print("values_list         :",
              list(Booking.objects.filter(slot=slot).values_list("name", "total_amount")))
        print("aggregate(Sum)      :",
              Booking.objects.filter(slot=slot).aggregate(revenue=Sum("total_amount")))
        print("Available slots     :", list(ParkingSlot.objects.filter(is_available=True)))
        print("Bookings per slot   :",
              list(ParkingSlot.objects.annotate(n=Count("bookings"))
                   .filter(n__gt=0).values_list("slot_id", "n")))

        # ---------------- UPDATE ----------------
        self.heading("UPDATE")

        # Method 1: modify the object and save()
        b1.duration = 4
        b1.save()                      # save() recalculates total_amount
        b1.refresh_from_db()
        print("After save()   -> duration:", b1.duration, "| total = ₹", b1.total_amount)

        # Method 2: queryset update() - one SQL UPDATE, many rows
        updated = Booking.objects.filter(slot=slot, name="Suresh B").update(duration=2, total_amount=60)
        print("update() changed", updated, "row(s)")

        # Method 3: update a slot's status
        slot.is_available = False
        slot.save(update_fields=["is_available"])
        print("Slot status    ->", ParkingSlot.objects.get(slot_id="DEMO1").is_available)

        # Method 4: update_or_create()
        obj, created = ParkingSlot.objects.update_or_create(
            slot_id="DEMO1", defaults={"hourly_rate": 35}
        )
        print("update_or_create -> created:", created, "| new rate: ₹", obj.hourly_rate)

        # ---------------- DELETE ----------------
        self.heading("DELETE")

        # Method 1: delete a single object
        b1.delete()
        print("Deleted one booking. Remaining:", Booking.objects.filter(slot=slot).count())

        # Method 2: queryset delete()
        deleted, details = Booking.objects.filter(slot=slot).delete()
        print("Queryset delete ->", deleted, "object(s):", details)

        # Clean up the demo slot
        slot.delete()
        print("Demo slot removed. Exists?", ParkingSlot.objects.filter(slot_id="DEMO1").exists())

        self.stdout.write(self.style.SUCCESS("\nCRUD demo finished. Your real data was not changed."))
