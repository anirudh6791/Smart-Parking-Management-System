
from django.contrib import admin
from .models import (
    Booking, ParkingSlot, Vehicle, Payment,
    Feedback, ParkingFeature, Document
)


@admin.register(ParkingSlot)
class ParkingSlotAdmin(admin.ModelAdmin):
    list_display = ("slot_id", "floor", "vehicle_type", "hourly_rate", "is_available")
    list_filter = ("floor", "vehicle_type", "is_available")
    list_editable = ("is_available",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("name", "vehicle_number", "slot", "date", "time", "duration", "total_amount")
    list_filter = ("date", "vehicle_type")
    search_fields = ("name", "vehicle_number", "phone")


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("vehicle_number", "user", "vehicle_type")
    search_fields = ("vehicle_number",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("booking", "amount", "payment_method", "is_paid")
    list_filter = ("payment_method", "is_paid")


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("user", "booking", "rating")


@admin.register(ParkingFeature)
class ParkingFeatureAdmin(admin.ModelAdmin):
    list_display = ("feature_name", "description")
    search_fields = ("feature_name",)

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "uploaded_at")
    search_fields = ("title", "user__username")