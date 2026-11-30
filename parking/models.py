
from django.db import models
from django.conf import settings
from django.conf import settings


class ParkingSlot(models.Model):
    VEHICLE_CHOICES = [("car", "Car"), ("bike", "Bike")]

    slot_id = models.CharField(max_length=10, unique=True)
    floor = models.CharField(max_length=30)
    vehicle_type = models.CharField(max_length=10, choices=VEHICLE_CHOICES)
    hourly_rate = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)

    features = models.ManyToManyField(
        "ParkingFeature",
        blank=True,
        related_name="parking_slots"
    )

    class Meta:
        ordering = ["slot_id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(hourly_rate__gt=0),
                name="positive_hourly_rate"
            )
        ]

    def __str__(self):
        return f"{self.slot_id} ({self.get_vehicle_type_display()})"


class Booking(models.Model):
    DURATION_CHOICES = [
        (1, "1 Hour"),
        (2, "2 Hours"),
        (3, "3 Hours"),
        (4, "4 Hours")
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        null=True,
        blank=True
    )

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=10)
    vehicle_number = models.CharField(max_length=15)
    vehicle_type = models.CharField(
        max_length=10,
        choices=ParkingSlot.VEHICLE_CHOICES
    )
    slot = models.ForeignKey(
        ParkingSlot,
        on_delete=models.PROTECT,
        related_name="bookings"
    )
    date = models.DateField()
    time = models.TimeField()
    duration = models.PositiveSmallIntegerField(choices=DURATION_CHOICES)
    message = models.TextField(blank=True)
    total_amount = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.total_amount = self.slot.hourly_rate * self.duration
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.slot.slot_id} on {self.date}"


class Vehicle(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vehicles"
    )
    vehicle_number = models.CharField(max_length=15, unique=True)
    vehicle_type = models.CharField(
        max_length=10,
        choices=ParkingSlot.VEHICLE_CHOICES
    )

    def __str__(self):
        return self.vehicle_number


class Payment(models.Model):
    PAYMENT_CHOICES = [
        ("cash", "Cash"),
        ("upi", "UPI"),
        ("card", "Card")
    ]

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name="payment"
    )
    amount = models.PositiveIntegerField()
    payment_method = models.CharField(
        max_length=10,
        choices=PAYMENT_CHOICES
    )
    is_paid = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="positive_payment_amount"
            )
        ]

    def __str__(self):
        return f"Payment for Booking {self.booking.id}"


class Feedback(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="feedbacks"
    )
    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name="feedback"
    )
    rating = models.PositiveSmallIntegerField()
    comments = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) &
                          models.Q(rating__lte=5),
                name="feedback_rating_1_to_5"
            )
        ]

    def __str__(self):
        return f"Feedback by {self.user}"


class ParkingFeature(models.Model):
    feature_name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.feature_name

class Document(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    title = models.CharField(max_length=100)
    file = models.FileField(upload_to="documents/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    profile_image = models.ImageField(
        upload_to='profile_images/',
        blank=True,
        null=True
    )

    def __str__(self):
        return self.user.username