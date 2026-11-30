
from django.urls import path

from . import views

urlpatterns = [
    # Home
    path("", views.home, name="home"),

    # Parking
    path("parking/", views.parking_slots, name="parking"),
    path("parking/availability/", views.check_availability, name="check_availability"),

    # Booking
    path("booking/", views.booking, name="booking"),
    path("booking/success/<int:pk>/", views.booking_success, name="booking_success"),
    path("bookings/", views.booking_list, name="booking_list"),
    path("bookings/<int:pk>/edit/", views.booking_edit, name="booking_edit"),
    path("bookings/<int:pk>/delete/", views.booking_delete, name="booking_delete"),

    # User Authentication
    path("signup/", views.signup, name="signup"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("profile/", views.profile, name="profile"),


    path("documents/", views.documents, name="documents"),
    path("documents/download/<int:pk>/", views.document_download, name="document_download"),

    # Vehicles
    path("vehicles/", views.vehicle_list, name="vehicle_list"),
    path("vehicles/add/", views.vehicle_create, name="vehicle_create"),
    path("vehicles/<int:pk>/edit/", views.vehicle_edit, name="vehicle_edit"),
    path("vehicles/<int:pk>/delete/", views.vehicle_delete, name="vehicle_delete"),

    # Payments
    path("payments/", views.payment_list, name="payment_list"),
    path("payments/add/", views.payment_create, name="payment_create"),
    path("payments/<int:pk>/edit/", views.payment_edit, name="payment_edit"),
    path("payments/<int:pk>/delete/", views.payment_delete, name="payment_delete"),

    # Parking Features (Staff)
    path("features/", views.feature_list, name="feature_list"),
    path("features/add/", views.feature_create, name="feature_create"),
    path("features/<int:pk>/edit/", views.feature_edit, name="feature_edit"),
    path("features/<int:pk>/delete/", views.feature_delete, name="feature_delete"),

    # Parking Slots Add/Edit (Staff)
    path("parking/add/", views.slot_create, name="slot_create"),
    path("parking/<int:pk>/edit/", views.slot_edit, name="slot_edit"),

    # Feedback
    path("feedback/", views.feedback_list, name="feedback_list"),
    path("feedback/add/", views.feedback_create, name="feedback_create"),
    path("feedback/<int:pk>/edit/", views.feedback_edit, name="feedback_edit"),
    path("feedback/<int:pk>/delete/", views.feedback_delete, name="feedback_delete"),
]
