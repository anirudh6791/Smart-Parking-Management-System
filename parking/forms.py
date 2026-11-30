
import re
from datetime import date, datetime, timedelta

from django import forms
from django.db.models import Q
from .models import Booking, ParkingSlot, Document, Vehicle, Payment, ParkingFeature, Feedback, UserProfile


class SlotChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        feature_names = [f.feature_name for f in obj.features.all()]
        features_text = ", ".join(feature_names) if feature_names else "No special features"
        return f"{obj.slot_id} - {obj.get_vehicle_type_display()} ({obj.floor}, ₹{obj.hourly_rate}/hr) - Features: {features_text}"


class BookingForm(forms.ModelForm):

    vehicle_type = forms.ChoiceField(
        choices=ParkingSlot.VEHICLE_CHOICES,
        widget=forms.RadioSelect
    )

    slot = SlotChoiceField(
        queryset=ParkingSlot.objects.none(),
        empty_label="-- Select Slot --"
    )

    duration = forms.ChoiceField(
        choices=[("", "-- Select Duration --")] + Booking.DURATION_CHOICES
    )

    class Meta:
        model = Booking
        fields = [
            "name", "email", "phone", "vehicle_number", "vehicle_type",
            "slot", "date", "time", "duration", "message",
        ]

        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Enter your full name"}),
            "email": forms.EmailInput(attrs={"placeholder": "Enter your email"}),
            "phone": forms.TextInput(attrs={"placeholder": "Enter your mobile number", "type": "tel"}),
            "vehicle_number": forms.TextInput(attrs={"placeholder": "Example: KA01AB1234"}),
            "date": forms.DateInput(attrs={"type": "date"}),
            "time": forms.TimeInput(attrs={"type": "time"}),
            "message": forms.Textarea(attrs={"rows": 4, "placeholder": "Enter any additional information"}),
        }

        labels = {
            "name": "Full Name:",
            "email": "Email:",
            "phone": "Mobile Number:",
            "vehicle_number": "Vehicle Number:",
            "date": "Parking Date:",
            "time": "Parking Time:",
            "message": "Additional Message:",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slot"].queryset = ParkingSlot.objects.prefetch_related("features").all()

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()

        if not re.fullmatch(r"\d{10}", phone):
            raise forms.ValidationError(
                "Please enter a valid 10-digit mobile number."
            )

        return phone

    def clean_vehicle_number(self):
        return self.cleaned_data["vehicle_number"].replace(" ", "").upper()

    def clean_duration(self):
        return int(self.cleaned_data["duration"])

    def clean_date(self):
        d = self.cleaned_data["date"]

        if self.instance.pk and d == self.instance.date:
            return d

        if d < date.today():
            raise forms.ValidationError("Parking date cannot be in the past.")

        return d

    def clean(self):
        cleaned = super().clean()

        slot = cleaned.get("slot")
        vtype = cleaned.get("vehicle_type")
        booking_date = cleaned.get("date")
        booking_time = cleaned.get("time")
        duration = cleaned.get("duration")

        if slot and vtype and slot.vehicle_type != vtype:
            self.add_error("slot", "Please select the correct vehicle slot.")

        if slot and booking_date and booking_time and duration:

            start = datetime.combine(booking_date, booking_time)
            end = start + timedelta(hours=int(duration))

            existing_bookings = Booking.objects.filter(
                slot=slot,
                date=booking_date
            )

            if self.instance.pk:
                existing_bookings = existing_bookings.exclude(
                    pk=self.instance.pk
                )

            for b in existing_bookings:
                old_start = datetime.combine(b.date, b.time)
                old_end = old_start + timedelta(hours=b.duration)

                if start < old_end and end > old_start:
                    self.add_error(
                        "slot",
                        "This parking slot is already booked during this time."
                    )
                    break

        return cleaned


# DOCUMENT UPLOAD FORM

class DocumentForm(forms.ModelForm):

    class Meta:
        model = Document
        fields = ["title", "file"]

    def clean_file(self):
        file = self.cleaned_data["file"]

        allowed_types = [".pdf", ".jpg", ".jpeg", ".png"]

        if not any(file.name.lower().endswith(ext) for ext in allowed_types):
            raise forms.ValidationError(
                "Only PDF, JPG and PNG files are allowed."
            )

        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "File size must be less than 5 MB."
            )

        return file


# VEHICLE FORM

class VehicleForm(forms.ModelForm):

    vehicle_type = forms.ChoiceField(
        choices=ParkingSlot.VEHICLE_CHOICES,
        widget=forms.RadioSelect
    )

    class Meta:
        model = Vehicle
        fields = ["vehicle_number", "vehicle_type"]

        widgets = {
            "vehicle_number": forms.TextInput(attrs={"placeholder": "Example: KA01AB1234"}),
        }

        labels = {
            "vehicle_number": "Vehicle Number:",
            "vehicle_type": "Vehicle Type:",
        }

    def clean_vehicle_number(self):
        vehicle_number = self.cleaned_data["vehicle_number"].replace(" ", "").upper()

        if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}", vehicle_number):
            raise forms.ValidationError(
                "Enter a valid vehicle number (Example: KA01AB1234)."
            )

        return vehicle_number


# PAYMENT FORM

class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment
        fields = ["booking", "amount", "payment_method", "is_paid"]

        labels = {
            "booking": "Booking:",
            "amount": "Amount (₹):",
            "payment_method": "Payment Method:",
            "is_paid": "Paid:",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["booking"].queryset = Booking.objects.filter(
                Q(payment__isnull=True) | Q(pk=self.instance.booking_id)
            )
        else:
            self.fields["booking"].queryset = Booking.objects.filter(
                payment__isnull=True
            )

    def clean_amount(self):
        amount = self.cleaned_data["amount"]

        if amount <= 0:
            raise forms.ValidationError("Amount must be greater than 0.")

        return amount


# PARKING FEATURE FORM

class ParkingFeatureForm(forms.ModelForm):

    class Meta:
        model = ParkingFeature
        fields = ["feature_name", "description"]

        widgets = {
            "feature_name": forms.TextInput(attrs={"placeholder": "Example: CCTV Camera"}),
            "description": forms.TextInput(attrs={"placeholder": "Short description (optional)"}),
        }

        labels = {
            "feature_name": "Feature Name:",
            "description": "Description:",
        }

    def clean_feature_name(self):
        return self.cleaned_data["feature_name"].strip()


# PARKING SLOT FORM

class ParkingSlotForm(forms.ModelForm):

    vehicle_type = forms.ChoiceField(
        choices=[("", "Select an option")] + ParkingSlot.VEHICLE_CHOICES,
        widget=forms.Select,
        label="Vehicle Type:"
    )

    features = forms.ModelMultipleChoiceField(
        queryset=ParkingFeature.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Features:"
    )

    class Meta:
        model = ParkingSlot
        fields = ["slot_id", "floor", "vehicle_type", "hourly_rate", "is_available", "features"]

        labels = {
            "slot_id": "Slot ID:",
            "floor": "Floor:",
            "hourly_rate": "Hourly Rate (₹):",
            "is_available": "Available:",
        }

    def clean_hourly_rate(self):
        rate = self.cleaned_data["hourly_rate"]

        if rate <= 0:
            raise forms.ValidationError("Hourly rate must be greater than 0.")

        return rate


# FEEDBACK FORM

class FeedbackForm(forms.ModelForm):

    RATING_CHOICES = [
        ("", "-- Select Rating --"),
        (1, "1 - Poor"),
        (2, "2 - Fair"),
        (3, "3 - Good"),
        (4, "4 - Very Good"),
        (5, "5 - Excellent"),
    ]

    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        label="Rating (1 to 5):"
    )

    class Meta:
        model = Feedback
        fields = ["booking", "rating", "comments"]

        widgets = {
            "comments": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Share your parking experience (optional)"
            }),
        }

        labels = {
            "booking": "Booking:",
            "comments": "Comments:",
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

        if self.instance.pk:
            self.fields["booking"].queryset = Booking.objects.filter(
                pk=self.instance.booking_id
            ).select_related("slot")
        elif user and not user.is_staff:
            self.fields["booking"].queryset = Booking.objects.filter(
                user=user,
                feedback__isnull=True
            ).select_related("slot")
        else:
            self.fields["booking"].queryset = Booking.objects.filter(
                feedback__isnull=True
            ).select_related("slot")

    def clean_rating(self):
        rating = int(self.cleaned_data["rating"])

        if rating < 1 or rating > 5:
            raise forms.ValidationError("Rating must be between 1 and 5.")

        return rating

    def clean_booking(self):
        booking = self.cleaned_data["booking"]

        if self.user and not self.user.is_staff and booking.user_id != self.user.id:
            raise forms.ValidationError(
                "You can only submit feedback for your own bookings."
            )

        return booking
class ProfileImageForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['profile_image']