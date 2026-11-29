import json
import re
import shutil
import tempfile
from datetime import date, datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import BookingForm, DocumentForm, FeedbackForm, ParkingFeatureForm, PaymentForm, VehicleForm
from .models import Booking, Document, Feedback, ParkingFeature, ParkingSlot, Payment, Vehicle


TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(ALLOWED_HOSTS=["*"], MEDIA_ROOT=TEMP_MEDIA_ROOT)
class BaseParkingTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()

    def setUp(self):
        self.customer1 = User.objects.create_user(username="cust1", password="pass1234")
        self.customer2 = User.objects.create_user(username="cust2", password="pass1234")
        self.staff = User.objects.create_user(username="staff1", password="pass1234", is_staff=True)

        self.car_slot = ParkingSlot.objects.create(
            slot_id="P101", floor="Ground Floor", vehicle_type="car", hourly_rate=30
        )
        self.bike_slot = ParkingSlot.objects.create(
            slot_id="P103", floor="Ground Floor", vehicle_type="bike", hourly_rate=15
        )
        self.future_date = date.today() + timedelta(days=1)


def tearDownModule():
    shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)


class CRUDTests(BaseParkingTestCase):
    def test_parking_slot_crud(self):
        self.client.force_login(self.staff)
        # Create
        res = self.client.post(reverse("slot_create"), {
            "slot_id": "P201",
            "floor": "Second Floor",
            "vehicle_type": "car",
            "hourly_rate": 40,
            "is_available": True,
        })
        self.assertEqual(res.status_code, 302)
        slot = ParkingSlot.objects.get(slot_id="P201")
        # Read
        res = self.client.get(reverse("parking"))
        self.assertContains(res, "P201")
        # Update
        res = self.client.post(reverse("slot_edit", args=[slot.pk]), {
            "slot_id": "P201",
            "floor": "Third Floor",
            "vehicle_type": "car",
            "hourly_rate": 50,
            "is_available": True,
        })
        self.assertEqual(res.status_code, 302)
        slot.refresh_from_db()
        self.assertEqual(slot.floor, "Third Floor")
        self.assertEqual(slot.hourly_rate, 50)
        # Delete (ORM level; no frontend slot_delete URL)
        slot.delete()
        self.assertFalse(ParkingSlot.objects.filter(slot_id="P201").exists())

    def test_booking_crud(self):
        self.client.force_login(self.customer1)
        # Create
        res = self.client.post(reverse("booking"), {
            "name": "Ravi Kumar",
            "email": "ravi@example.com",
            "phone": "9876543210",
            "vehicle_number": "KA01AB1234",
            "vehicle_type": "car",
            "slot": self.car_slot.pk,
            "date": self.future_date.strftime("%Y-%m-%d"),
            "time": "10:00",
            "duration": 2,
            "message": "Near gate",
        })
        self.assertEqual(res.status_code, 302)
        b = Booking.objects.get(vehicle_number="KA01AB1234")
        self.assertEqual(b.total_amount, 60)
        # Read
        res = self.client.get(reverse("booking_list"))
        self.assertContains(res, "KA01AB1234")
        # Update
        res = self.client.post(reverse("booking_edit", args=[b.pk]), {
            "name": "Ravi Kumar",
            "email": "ravi@example.com",
            "phone": "9876543210",
            "vehicle_number": "KA01AB1234",
            "vehicle_type": "car",
            "slot": self.car_slot.pk,
            "date": self.future_date.strftime("%Y-%m-%d"),
            "time": "10:00",
            "duration": 3,
            "message": "Updated",
        })
        self.assertEqual(res.status_code, 302)
        b.refresh_from_db()
        self.assertEqual(b.duration, 3)
        self.assertEqual(b.total_amount, 90)
        # Delete
        res = self.client.post(reverse("booking_delete", args=[b.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Booking.objects.filter(pk=b.pk).exists())

    def test_vehicle_crud(self):
        self.client.force_login(self.customer1)
        # Create
        res = self.client.post(reverse("vehicle_create"), {
            "vehicle_number": "KA05CD5678",
            "vehicle_type": "car",
        })
        self.assertEqual(res.status_code, 302)
        v = Vehicle.objects.get(vehicle_number="KA05CD5678")
        # Read
        res = self.client.get(reverse("vehicle_list"))
        self.assertContains(res, "KA05CD5678")
        # Update
        res = self.client.post(reverse("vehicle_edit", args=[v.pk]), {
            "vehicle_number": "KA05CD9999",
            "vehicle_type": "bike",
        })
        self.assertEqual(res.status_code, 302)
        v.refresh_from_db()
        self.assertEqual(v.vehicle_number, "KA05CD9999")
        # Delete
        res = self.client.post(reverse("vehicle_delete", args=[v.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Vehicle.objects.filter(pk=v.pk).exists())

    def test_payment_crud(self):
        b = Booking.objects.create(
            user=self.customer1, name="Ravi", email="ravi@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=self.car_slot,
            date=self.future_date, time=time(10, 0), duration=2
        )
        self.client.force_login(self.staff)
        # Create
        res = self.client.post(reverse("payment_create"), {
            "booking": b.pk,
            "amount": 60,
            "payment_method": "upi",
            "is_paid": True,
        })
        self.assertEqual(res.status_code, 302)
        p = Payment.objects.get(booking=b)
        # Read
        res = self.client.get(reverse("payment_list"))
        self.assertContains(res, "UPI")
        # Update
        res = self.client.post(reverse("payment_edit", args=[p.pk]), {
            "booking": b.pk,
            "amount": 70,
            "payment_method": "card",
            "is_paid": False,
        })
        self.assertEqual(res.status_code, 302)
        p.refresh_from_db()
        self.assertEqual(p.amount, 70)
        self.assertEqual(p.payment_method, "card")
        # Delete
        res = self.client.post(reverse("payment_delete", args=[p.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Payment.objects.filter(pk=p.pk).exists())

    def test_document_upload_and_download(self):
        self.client.force_login(self.customer1)
        pdf = SimpleUploadedFile("rc_book.pdf", b"%PDF-1.4 test content", content_type="application/pdf")
        res = self.client.post(reverse("documents"), {
            "title": "My RC Book",
            "file": pdf,
        })
        self.assertEqual(res.status_code, 302)
        doc = Document.objects.get(title="My RC Book")
        # View
        res = self.client.get(reverse("documents"))
        self.assertContains(res, "My RC Book")
        # Download
        res = self.client.get(reverse("document_download", args=[doc.pk]))
        self.assertEqual(res.status_code, 200)
        content = b"".join(res.streaming_content)
        self.assertEqual(content, b"%PDF-1.4 test content")

    def test_feedback_crud(self):
        b = Booking.objects.create(
            user=self.customer1, name="Ravi", email="ravi@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=self.car_slot,
            date=self.future_date, time=time(10, 0), duration=2
        )
        self.client.force_login(self.customer1)
        # Create
        res = self.client.post(reverse("feedback_create"), {
            "booking": b.pk,
            "rating": 5,
            "comments": "Great parking!",
        })
        self.assertEqual(res.status_code, 302)
        fb = Feedback.objects.get(booking=b)
        # Read
        res = self.client.get(reverse("feedback_list"))
        self.assertContains(res, "Great parking!")
        # Update
        res = self.client.post(reverse("feedback_edit", args=[fb.pk]), {
            "booking": b.pk,
            "rating": 4,
            "comments": "Good overall",
        })
        self.assertEqual(res.status_code, 302)
        fb.refresh_from_db()
        self.assertEqual(fb.rating, 4)
        self.assertEqual(fb.comments, "Good overall")
        # Delete
        res = self.client.post(reverse("feedback_delete", args=[fb.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Feedback.objects.filter(pk=fb.pk).exists())

    def test_parking_feature_crud(self):
        self.client.force_login(self.staff)
        # Create
        res = self.client.post(reverse("feature_create"), {
            "feature_name": "EV Charging",
            "description": "Fast charger",
        })
        self.assertEqual(res.status_code, 302)
        f = ParkingFeature.objects.get(feature_name="EV Charging")
        # Read
        res = self.client.get(reverse("feature_list"))
        self.assertContains(res, "EV Charging")
        # Update
        res = self.client.post(reverse("feature_edit", args=[f.pk]), {
            "feature_name": "EV Fast Charging",
            "description": "Updated",
        })
        self.assertEqual(res.status_code, 302)
        f.refresh_from_db()
        self.assertEqual(f.feature_name, "EV Fast Charging")
        # Delete
        res = self.client.post(reverse("feature_delete", args=[f.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(ParkingFeature.objects.filter(pk=f.pk).exists())


class PermissionTests(BaseParkingTestCase):
    def test_unauthenticated_users_redirected_to_login(self):
        protected_urls = [
            reverse("home"),
            reverse("booking"),
            reverse("booking_list"),
            reverse("vehicle_list"),
            reverse("payment_list"),
            reverse("feedback_list"),
            reverse("feature_list"),
            reverse("documents"),
        ]
        for url in protected_urls:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 302)
            self.assertIn("/login/", res.url)

    def test_customer_cannot_access_staff_pages(self):
        self.client.force_login(self.customer1)
        self.assertEqual(self.client.get(reverse("home")).status_code, 302)
        for url_name in ["feature_list", "feature_create", "slot_create", "payment_create"]:
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 302)

    def test_customer_cannot_manage_other_customers_data(self):
        other_booking = Booking.objects.create(
            user=self.customer2, name="Cust2", email="c2@example.com", phone="9123456789",
            vehicle_number="KA02XY1111", vehicle_type="car", slot=self.car_slot,
            date=self.future_date, time=time(11, 0), duration=1
        )
        other_vehicle = Vehicle.objects.create(
            user=self.customer2, vehicle_number="KA02XY1111", vehicle_type="car"
        )
        other_feedback = Feedback.objects.create(
            user=self.customer2, booking=other_booking, rating=3, comments="Okay"
        )
        other_doc = Document.objects.create(
            user=self.customer2, title="Secret",
            file=SimpleUploadedFile("secret.pdf", b"%PDF-1.4 secret")
        )

        self.client.force_login(self.customer1)
        self.assertEqual(self.client.post(reverse("booking_edit", args=[other_booking.pk]), {}).status_code, 302)
        self.assertEqual(self.client.post(reverse("booking_delete", args=[other_booking.pk])).status_code, 302)
        self.assertTrue(Booking.objects.filter(pk=other_booking.pk).exists())

        self.assertEqual(self.client.post(reverse("vehicle_edit", args=[other_vehicle.pk]), {}).status_code, 302)
        self.assertEqual(self.client.post(reverse("vehicle_delete", args=[other_vehicle.pk])).status_code, 302)
        self.assertTrue(Vehicle.objects.filter(pk=other_vehicle.pk).exists())

        self.assertEqual(self.client.post(reverse("feedback_edit", args=[other_feedback.pk]), {}).status_code, 302)
        self.assertEqual(self.client.post(reverse("feedback_delete", args=[other_feedback.pk])).status_code, 302)
        self.assertTrue(Feedback.objects.filter(pk=other_feedback.pk).exists())

        # document_download filters by user=request.user -> returns 404 for another user's doc
        self.assertEqual(self.client.get(reverse("document_download", args=[other_doc.pk])).status_code, 404)

    def test_staff_can_access_dashboard_and_manage_all_records(self):
        b = Booking.objects.create(
            user=self.customer1, name="Cust1", email="c1@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=self.car_slot,
            date=self.future_date, time=time(10, 0), duration=1
        )
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
        self.assertContains(self.client.get(reverse("booking_list")), "KA01AB1234")
        res = self.client.post(reverse("booking_delete", args=[b.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Booking.objects.filter(pk=b.pk).exists())


class ValidationAndDuplicateTests(BaseParkingTestCase):
    def test_invalid_email_and_phone(self):
        form = BookingForm(data={
            "name": "Ravi",
            "email": "not-an-email",
            "phone": "12345",
            "vehicle_number": "KA01AB1234",
            "vehicle_type": "car",
            "slot": self.car_slot.pk,
            "date": self.future_date,
            "time": "10:00",
            "duration": 1,
        })
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
        self.assertIn("phone", form.errors)

    def test_duplicate_vehicle_number(self):
        Vehicle.objects.create(user=self.customer1, vehicle_number="KA01AB1234", vehicle_type="car")
        form = VehicleForm(data={"vehicle_number": "KA01AB1234", "vehicle_type": "car"})
        self.assertFalse(form.is_valid())
        self.assertIn("vehicle_number", form.errors)

    def test_duplicate_parking_feature_name(self):
        ParkingFeature.objects.create(feature_name="CCTV")
        form = ParkingFeatureForm(data={"feature_name": "CCTV", "description": "Camera"})
        self.assertFalse(form.is_valid())
        self.assertIn("feature_name", form.errors)

    def test_duplicate_feedback_and_invalid_rating(self):
        b = Booking.objects.create(
            user=self.customer1, name="Ravi", email="r@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=self.car_slot,
            date=self.future_date, time=time(10, 0), duration=1
        )
        Feedback.objects.create(user=self.customer1, booking=b, rating=5)
        # Duplicate feedback for same booking: booking not in queryset
        dup_form = FeedbackForm(data={"booking": b.pk, "rating": 4, "comments": "Again"}, user=self.customer1)
        self.assertFalse(dup_form.is_valid())
        self.assertIn("booking", dup_form.errors)

        # Invalid rating outside 1-5
        b2 = Booking.objects.create(
            user=self.customer1, name="Ravi", email="r@example.com", phone="9876543210",
            vehicle_number="KA01AB9999", vehicle_type="bike", slot=self.bike_slot,
            date=self.future_date, time=time(12, 0), duration=1
        )
        bad_rating = FeedbackForm(data={"booking": b2.pk, "rating": 6, "comments": "Bad"}, user=self.customer1)
        self.assertFalse(bad_rating.is_valid())
        self.assertIn("rating", bad_rating.errors)

    def test_slot_vehicle_type_mismatch_and_overlapping_booking(self):
        # Mismatch: car vehicle_type with bike slot
        mismatch = BookingForm(data={
            "name": "Ravi", "email": "r@example.com", "phone": "9876543210",
            "vehicle_number": "KA01AB1234", "vehicle_type": "car",
            "slot": self.bike_slot.pk, "date": self.future_date, "time": "10:00", "duration": 2,
        })
        self.assertFalse(mismatch.is_valid())
        self.assertIn("slot", mismatch.errors)

        # Existing booking 10:00-12:00
        Booking.objects.create(
            user=self.customer1, name="Ravi", email="r@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=self.car_slot,
            date=self.future_date, time=time(10, 0), duration=2
        )
        # Overlapping 11:00-13:00
        overlap = BookingForm(data={
            "name": "Amit", "email": "a@example.com", "phone": "9876543211",
            "vehicle_number": "KA02CD5678", "vehicle_type": "car",
            "slot": self.car_slot.pk, "date": self.future_date, "time": "11:00", "duration": 2,
        })
        self.assertFalse(overlap.is_valid())
        self.assertIn("slot", overlap.errors)

    def test_booking_occupied_slot_excluded_from_available_slots(self):
        now = timezone.localtime(timezone.now())
        Booking.objects.create(
            user=self.customer1, name="NowUser", email="n@example.com", phone="9876543210",
            vehicle_number="KA01AB1234", vehicle_type="car", slot=self.car_slot,
            date=now.date(), time=now.time().replace(second=0, microsecond=0), duration=2
        )
        self.client.force_login(self.customer1)
        res = self.client.get(reverse("booking"))
        available_ids = [item["id"] for item in res.context["available_slots_data"]]
        self.assertNotIn(str(self.car_slot.id), available_ids)
        self.assertIn(str(self.bike_slot.id), available_ids)

    def test_invalid_document_type_and_size(self):
        bad_ext = SimpleUploadedFile("virus.exe", b"MZ...", content_type="application/octet-stream")
        f1 = DocumentForm(data={"title": "Bad"}, files={"file": bad_ext})
        self.assertFalse(f1.is_valid())
        self.assertIn("file", f1.errors)

        too_big = SimpleUploadedFile("big.pdf", b"a" * (5 * 1024 * 1024 + 1), content_type="application/pdf")
        f2 = DocumentForm(data={"title": "Big"}, files={"file": too_big})
        self.assertFalse(f2.is_valid())
        self.assertIn("file", f2.errors)


class DashboardTests(BaseParkingTestCase):
    def test_dashboard_counts_and_revenue_reports(self):
        now = timezone.localtime(timezone.now())
        today = timezone.localdate()
        # Active booking right now on car_slot (30 * 2 = 60)
        Booking.objects.create(
            user=self.customer1, name="TodayUser", email="t@example.com", phone="9876543210",
            vehicle_number="KA01AB1111", vehicle_type="car", slot=self.car_slot,
            date=today, time=now.time().replace(second=0, microsecond=0), duration=2
        )
        # Booking on another date (15 * 3 = 45)
        other_day = today - timedelta(days=2)
        Booking.objects.create(
            user=self.customer1, name="PastUser", email="p@example.com", phone="9876543210",
            vehicle_number="KA01AB2222", vehicle_type="bike", slot=self.bike_slot,
            date=other_day, time=time(9, 0), duration=3
        )

        self.client.force_login(self.staff)
        # Default (today)
        res = self.client.get(reverse("home"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["total_slots"], 2)
        self.assertEqual(res.context["occupied_slots"], 1)
        self.assertEqual(res.context["available_slots"], 1)
        self.assertEqual(res.context["period_bookings_count"], 1)
        self.assertEqual(res.context["period_revenue"], 60)

        # Particular date
        res = self.client.get(reverse("home"), {"period": "date", "date": other_day.strftime("%Y-%m-%d")})
        self.assertEqual(res.context["period_bookings_count"], 1)
        self.assertEqual(res.context["period_revenue"], 45)

        # This week & This month & Custom range
        res_week = self.client.get(reverse("home"), {"period": "week"})
        self.assertGreaterEqual(res_week.context["period_bookings_count"], 1)

        res_month = self.client.get(reverse("home"), {"period": "month"})
        self.assertGreaterEqual(res_month.context["period_bookings_count"], 1)

        res_custom = self.client.get(reverse("home"), {
            "period": "custom",
            "start_date": other_day.strftime("%Y-%m-%d"),
            "end_date": today.strftime("%Y-%m-%d"),
        })
        self.assertEqual(res_custom.context["period_bookings_count"], 2)
        self.assertEqual(res_custom.context["period_revenue"], 105)


class ParkingFeatureIntegrationTests(BaseParkingTestCase):
    def test_features_assigned_and_visible_on_parking_and_booking(self):
        f1 = ParkingFeature.objects.create(feature_name="CCTV")
        f2 = ParkingFeature.objects.create(feature_name="Covered")
        self.client.force_login(self.staff)

        res = self.client.post(reverse("slot_edit", args=[self.car_slot.pk]), {
            "slot_id": self.car_slot.slot_id,
            "floor": self.car_slot.floor,
            "vehicle_type": self.car_slot.vehicle_type,
            "hourly_rate": self.car_slot.hourly_rate,
            "is_available": True,
            "features": [f1.pk, f2.pk],
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(self.car_slot.features.count(), 2)

        # Visible on /parking/
        res_parking = self.client.get(reverse("parking"))
        self.assertContains(res_parking, "CCTV")
        self.assertContains(res_parking, "Covered")

        # Visible in /booking/ JSON data, dropdown labels, and JS update hook
        self.client.force_login(self.customer1)
        res_booking = self.client.get(reverse("booking"))
        html = res_booking.content.decode()
        self.assertIn("Features: CCTV, Covered", html)
        self.assertIn("Features: No special features", html)
        self.assertIn("updateSlotFeatures", html)
        self.assertIn('slot.addEventListener("change", updateSlotFeatures)', html)
