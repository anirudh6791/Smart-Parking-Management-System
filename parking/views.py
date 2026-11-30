
from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import FileResponse, JsonResponse

from datetime import datetime, timedelta
from django.utils import timezone

from .forms import BookingForm, DocumentForm, VehicleForm, PaymentForm, ParkingFeatureForm, ParkingSlotForm, FeedbackForm, ProfileImageForm
from .models import Booking, ParkingSlot, Document, Vehicle, Payment, ParkingFeature, Feedback, UserProfile


def get_occupied_slot_ids():
    now = timezone.localtime(timezone.now())
    current_tz = timezone.get_current_timezone()

    occupied_slots = set()
    bookings = Booking.objects.all()

    for booking in bookings:
        start = datetime.combine(booking.date, booking.time)
        start = timezone.make_aware(start, current_tz)
        end = start + timedelta(hours=booking.duration)

        if start <= now < end:
            occupied_slots.add(booking.slot_id)

    return occupied_slots


@user_passes_test(lambda user: user.is_staff, login_url="login")
def home(request):
    total_slots = ParkingSlot.objects.count()
    occupied_slot_ids = get_occupied_slot_ids()

    occupied_slots = len(occupied_slot_ids)
    available_slots = total_slots - occupied_slots

    total_bookings = Booking.objects.count()

    total_revenue = Booking.objects.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    recent_bookings = Booking.objects.select_related("slot")[:5]

    # Date-wise booking and revenue report
    today = timezone.localdate()
    period = request.GET.get("period", "today")
    selected_date = request.GET.get("date", "")
    start_date = request.GET.get("start_date", "")
    end_date = request.GET.get("end_date", "")

    if period == "date":
        if selected_date:
            try:
                parsed_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
            except ValueError:
                parsed_date = today
                selected_date = today.strftime("%Y-%m-%d")
        else:
            parsed_date = today
            selected_date = today.strftime("%Y-%m-%d")

        report_bookings = Booking.objects.filter(date=parsed_date)
        period_label = f"Particular Date ({parsed_date})"

    elif period == "week":
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        report_bookings = Booking.objects.filter(date__range=[week_start, week_end])
        period_label = f"This Week ({week_start} to {week_end})"

    elif period == "month":
        report_bookings = Booking.objects.filter(
            date__year=today.year,
            date__month=today.month
        )
        period_label = f"This Month ({today.strftime('%B %Y')})"

    elif period == "custom":
        if start_date and end_date:
            try:
                start_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
                end_obj = datetime.strptime(end_date, "%Y-%m-%d").date()
                if start_obj > end_obj:
                    messages.error(request, "Start date cannot be after end date.")
                    report_bookings = Booking.objects.none()
                    period_label = "Custom Date Range (invalid range)"
                else:
                    report_bookings = Booking.objects.filter(date__range=[start_obj, end_obj])
                    period_label = f"Custom Range ({start_obj} to {end_obj})"
            except ValueError:
                report_bookings = Booking.objects.none()
                period_label = "Custom Date Range (invalid date)"
        else:
            report_bookings = Booking.objects.none()
            period_label = "Custom Date Range (select start and end dates)"

    else:
        period = "today"
        report_bookings = Booking.objects.filter(date=today)
        period_label = f"Today ({today})"

    report_bookings = report_bookings.select_related("slot").order_by("-date", "-time")
    period_bookings_count = report_bookings.count()
    period_revenue = report_bookings.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    return render(request, "index.html", {
        "total_slots": total_slots,
        "available_slots": available_slots,
        "occupied_slots": occupied_slots,
        "total_bookings": total_bookings,
        "total_revenue": total_revenue,
        "recent_bookings": recent_bookings,
        "period": period,
        "selected_date": selected_date,
        "start_date": start_date,
        "end_date": end_date,
        "period_label": period_label,
        "period_bookings_count": period_bookings_count,
        "period_revenue": period_revenue,
        "report_bookings": report_bookings,
    })




def parking_slots(request):

    if request.method == "POST":
        vehicle_type = request.POST.get("vehicle_type")

        if vehicle_type in ["car", "bike"]:
            request.session["preferred_vehicle_type"] = vehicle_type

            response = redirect("parking")
            response.set_cookie(
                "preferred_vehicle_type",
                vehicle_type,
                max_age=30 * 24 * 60 * 60
            )
            return response

    preferred_type = request.session.get("preferred_vehicle_type")

    if preferred_type not in ["car", "bike"]:
        preferred_type = request.COOKIES.get("preferred_vehicle_type")

    if preferred_type not in ["car", "bike"]:
        preferred_type = None

    slots = ParkingSlot.objects.prefetch_related("features").all()

    if preferred_type:
        slots = slots.filter(vehicle_type=preferred_type)

    occupied_slot_ids = get_occupied_slot_ids()

    for slot in slots:
        slot.is_available = slot.id not in occupied_slot_ids

    return render(request, "parking.html", {
        "slots": slots,
        "preferred_type": preferred_type
    })


def check_availability(request):
    total_slots = ParkingSlot.objects.count()
    occupied_slot_ids = get_occupied_slot_ids()
    occupied_slots = len(occupied_slot_ids)
    available_slots = total_slots - occupied_slots

    return JsonResponse({
        "total_slots": total_slots,
        "available_slots": available_slots,
        "occupied_slots": occupied_slots,
    })



# CREATE BOOKING

@login_required
def booking(request):
    if request.method == "POST":
        form = BookingForm(request.POST)

        if form.is_valid():
            new_booking = form.save(commit=False)
            new_booking.user = request.user
            new_booking.save()

            messages.success(request, "Parking booked successfully!")
            return redirect("booking_success", pk=new_booking.pk)
    else:
        form = BookingForm()

    slots = ParkingSlot.objects.prefetch_related("features").all()
    occupied_slot_ids = get_occupied_slot_ids()
    available_slots_data = []
    for s in slots:
        if s.is_available and s.id not in occupied_slot_ids:
            feature_names = [f.feature_name for f in s.features.all()]
            features_text = ", ".join(feature_names) if feature_names else "No special features"
            available_slots_data.append({
                "id": str(s.id),
                "label": f"{s.slot_id} - {s.get_vehicle_type_display()} ({s.floor}, ₹{s.hourly_rate}/hr) - Features: {features_text}",
                "vehicle_type": s.vehicle_type,
                "features": features_text,
            })

    return render(request, "booking.html", {
        "form": form,
        "available_slots_data": available_slots_data,
    })


# BOOKING SUCCESS

@login_required
def booking_success(request, pk):
    obj = get_object_or_404(Booking, pk=pk)

    if not request.user.is_staff and obj.user_id != request.user.id:
        return redirect("booking_list")

    return render(request, "booking_success.html", {"booking": obj})


# READ BOOKINGS

@login_required
def booking_list(request):
    if request.user.is_staff:
        bookings = Booking.objects.select_related("slot")
    else:
        bookings = Booking.objects.filter(
            user=request.user
        ).select_related("slot")

    q = request.GET.get("q", "").strip()

    if q:
        bookings = bookings.filter(
            Q(name__icontains=q) |
            Q(vehicle_number__icontains=q) |
            Q(phone__icontains=q)
        )

    return render(request, "booking_list.html", {
        "bookings": bookings,
        "q": q
    })


# UPDATE BOOKING

@login_required
def booking_edit(request, pk):
    obj = get_object_or_404(Booking, pk=pk)

    if not request.user.is_staff and obj.user_id != request.user.id:
        messages.error(request, "You cannot edit another user's booking.")
        return redirect("booking_list")

    if request.method == "POST":
        form = BookingForm(request.POST, instance=obj)

        if form.is_valid():
            form.save()
            messages.success(request, "Booking updated successfully!")
            return redirect("booking_list")
    else:
        form = BookingForm(instance=obj)

    return render(request, "booking_edit.html", {
        "form": form,
        "booking": obj
    })


# DELETE BOOKING

@login_required
def booking_delete(request, pk):
    obj = get_object_or_404(Booking, pk=pk)

    if not request.user.is_staff and obj.user_id != request.user.id:
        messages.error(request, "You cannot delete another user's booking.")
        return redirect("booking_list")

    if request.method == "POST":
        obj.delete()
        messages.success(request, "Booking deleted successfully!")
        return redirect("booking_list")

    return render(request, "booking_confirm_delete.html", {
        "booking": obj
    })


# USER SIGNUP

def signup(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("home")
        return redirect("parking")

    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully!")
            return redirect("parking")
    else:
        form = UserCreationForm()

    return render(request, "signup.html", {"form": form})


# USER LOGIN

def user_login(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("home")
        return redirect("parking")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, "Login successful!")

            if user.is_staff:
                return redirect("home")
            return redirect("parking")
    else:
        form = AuthenticationForm()

    return render(request, "login.html", {"form": form})


# USER LOGOUT

def user_logout(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "Logged out successfully!")

    return redirect("login")


# DOCUMENT UPLOAD AND VIEW

@login_required
def documents(request):
    if request.method == "POST":
        form = DocumentForm(request.POST, request.FILES)

        if form.is_valid():
            document = form.save(commit=False)
            document.user = request.user
            document.save()

            messages.success(request, "Document uploaded successfully!")
            return redirect("documents")
    else:
        form = DocumentForm()

    if request.user.is_staff:
        document_list = Document.objects.all()
    else:
        document_list = Document.objects.filter(user=request.user)

    return render(request, "documents.html", {
        "form": form,
        "documents": document_list
    })


# DOCUMENT DOWNLOAD

@login_required
def document_download(request, pk):
    if request.user.is_staff:
        document = get_object_or_404(Document, pk=pk)
    else:
        document = get_object_or_404(
            Document, pk=pk, user=request.user
        )

    return FileResponse(
        document.file.open("rb"),
        as_attachment=True,
        filename=document.file.name.split("/")[-1]
    )


# VEHICLE CRUD

@login_required
def vehicle_list(request):
    if request.user.is_staff:
        vehicles = Vehicle.objects.select_related("user").all()
    else:
        vehicles = Vehicle.objects.filter(user=request.user)

    return render(request, "vehicle_list.html", {
        "vehicles": vehicles
    })


@login_required
def vehicle_create(request):
    if request.method == "POST":
        form = VehicleForm(request.POST)

        if form.is_valid():
            vehicle = form.save(commit=False)
            vehicle.user = request.user
            vehicle.save()

            messages.success(request, "Vehicle added successfully!")
            return redirect("vehicle_list")
    else:
        form = VehicleForm()

    return render(request, "vehicle_form.html", {
        "form": form,
        "editing": False
    })


@login_required
def vehicle_edit(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)

    if not request.user.is_staff and vehicle.user_id != request.user.id:
        messages.error(request, "You cannot edit another user's vehicle.")
        return redirect("vehicle_list")

    if request.method == "POST":
        form = VehicleForm(request.POST, instance=vehicle)

        if form.is_valid():
            form.save()
            messages.success(request, "Vehicle updated successfully!")
            return redirect("vehicle_list")
    else:
        form = VehicleForm(instance=vehicle)

    return render(request, "vehicle_form.html", {
        "form": form,
        "vehicle": vehicle,
        "editing": True
    })


@login_required
def vehicle_delete(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)

    if not request.user.is_staff and vehicle.user_id != request.user.id:
        messages.error(request, "You cannot delete another user's vehicle.")
        return redirect("vehicle_list")

    if request.method == "POST":
        vehicle.delete()
        messages.success(request, "Vehicle deleted successfully!")
        return redirect("vehicle_list")

    return render(request, "vehicle_confirm_delete.html", {
        "vehicle": vehicle
    })


# PAYMENT CRUD

@login_required
def payment_list(request):
    if request.user.is_staff:
        payments = Payment.objects.select_related("booking", "booking__slot", "booking__user").all()
    else:
        payments = Payment.objects.filter(
            booking__user=request.user
        ).select_related("booking", "booking__slot")

    return render(request, "payment_list.html", {
        "payments": payments
    })


@login_required
def payment_create(request):
    if not request.user.is_staff:
        messages.error(request, "Only staff can add payments.")
        return redirect("payment_list")

    if request.method == "POST":
        form = PaymentForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Payment added successfully!")
            return redirect("payment_list")
    else:
        form = PaymentForm()

    return render(request, "payment_form.html", {
        "form": form,
        "editing": False
    })


@login_required
def payment_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Only staff can edit payments.")
        return redirect("payment_list")

    payment = get_object_or_404(Payment, pk=pk)

    if request.method == "POST":
        form = PaymentForm(request.POST, instance=payment)

        if form.is_valid():
            form.save()
            messages.success(request, "Payment updated successfully!")
            return redirect("payment_list")
    else:
        form = PaymentForm(instance=payment)

    return render(request, "payment_form.html", {
        "form": form,
        "payment": payment,
        "editing": True
    })


@login_required
def payment_delete(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Only staff can delete payments.")
        return redirect("payment_list")

    payment = get_object_or_404(Payment, pk=pk)

    if request.method == "POST":
        payment.delete()
        messages.success(request, "Payment deleted successfully!")
        return redirect("payment_list")

    return render(request, "payment_confirm_delete.html", {
        "payment": payment
    })


# PARKING FEATURE CRUD (STAFF ONLY)

@login_required
def feature_list(request):
    if not request.user.is_staff:
        messages.error(request, "Only staff can manage parking features.")
        return redirect("parking")

    features = ParkingFeature.objects.all().order_by("feature_name")
    return render(request, "feature_list.html", {
        "features": features
    })


@login_required
def feature_create(request):
    if not request.user.is_staff:
        messages.error(request, "Only staff can add parking features.")
        return redirect("parking")

    if request.method == "POST":
        form = ParkingFeatureForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Parking feature added successfully!")
            return redirect("feature_list")
    else:
        form = ParkingFeatureForm()

    return render(request, "feature_form.html", {
        "form": form,
        "editing": False
    })


@login_required
def feature_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Only staff can edit parking features.")
        return redirect("parking")

    feature = get_object_or_404(ParkingFeature, pk=pk)

    if request.method == "POST":
        form = ParkingFeatureForm(request.POST, instance=feature)

        if form.is_valid():
            form.save()
            messages.success(request, "Parking feature updated successfully!")
            return redirect("feature_list")
    else:
        form = ParkingFeatureForm(instance=feature)

    return render(request, "feature_form.html", {
        "form": form,
        "feature": feature,
        "editing": True
    })


@login_required
def feature_delete(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Only staff can delete parking features.")
        return redirect("parking")

    feature = get_object_or_404(ParkingFeature, pk=pk)

    if request.method == "POST":
        feature.delete()
        messages.success(request, "Parking feature deleted successfully!")
        return redirect("feature_list")

    return render(request, "feature_confirm_delete.html", {
        "feature": feature
    })


# PARKING SLOT ADD / EDIT (STAFF ONLY, WITH FEATURES)

@login_required
def slot_create(request):
    if not request.user.is_staff:
        messages.error(request, "Only staff can add parking slots.")
        return redirect("parking")

    if request.method == "POST":
        form = ParkingSlotForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Parking slot added successfully!")
            return redirect("parking")
    else:
        form = ParkingSlotForm()

    return render(request, "slot_form.html", {
        "form": form,
        "editing": False
    })


@login_required
def slot_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Only staff can edit parking slots.")
        return redirect("parking")

    slot = get_object_or_404(ParkingSlot, pk=pk)

    if request.method == "POST":
        form = ParkingSlotForm(request.POST, instance=slot)

        if form.is_valid():
            form.save()
            messages.success(request, "Parking slot updated successfully!")
            return redirect("parking")
    else:
        form = ParkingSlotForm(instance=slot)

    return render(request, "slot_form.html", {
        "form": form,
        "slot": slot,
        "editing": True
    })


# FEEDBACK CRUD

@login_required
def feedback_list(request):
    if request.user.is_staff:
        feedbacks = Feedback.objects.select_related(
            "user", "booking", "booking__slot"
        ).all()
    else:
        feedbacks = Feedback.objects.filter(
            user=request.user
        ).select_related("booking", "booking__slot")

    return render(request, "feedback_list.html", {
        "feedbacks": feedbacks
    })


@login_required
def feedback_create(request):
    if request.method == "POST":
        form = FeedbackForm(request.POST, user=request.user)

        if form.is_valid():
            feedback = form.save(commit=False)
            if request.user.is_staff and feedback.booking.user:
                feedback.user = feedback.booking.user
            else:
                feedback.user = request.user
            feedback.save()

            messages.success(request, "Feedback submitted successfully!")
            return redirect("feedback_list")
    else:
        form = FeedbackForm(user=request.user)

    return render(request, "feedback_form.html", {
        "form": form,
        "editing": False
    })


@login_required
def feedback_edit(request, pk):
    feedback = get_object_or_404(Feedback, pk=pk)

    if not request.user.is_staff and feedback.user_id != request.user.id:
        messages.error(request, "You cannot edit another user's feedback.")
        return redirect("feedback_list")

    if request.method == "POST":
        form = FeedbackForm(request.POST, instance=feedback, user=request.user)

        if form.is_valid():
            form.save()
            messages.success(request, "Feedback updated successfully!")
            return redirect("feedback_list")
    else:
        form = FeedbackForm(instance=feedback, user=request.user)

    return render(request, "feedback_form.html", {
        "form": form,
        "feedback": feedback,
        "editing": True
    })


@login_required
def feedback_delete(request, pk):
    feedback = get_object_or_404(Feedback, pk=pk)

    if not request.user.is_staff and feedback.user_id != request.user.id:
        messages.error(request, "You cannot delete another user's feedback.")
        return redirect("feedback_list")

    if request.method == "POST":
        feedback.delete()
        messages.success(request, "Feedback deleted successfully!")
        return redirect("feedback_list")

    return render(request, "feedback_confirm_delete.html", {
        "feedback": feedback
    })

@login_required
def profile(request):
    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    # Remove profile picture
    if request.method == 'POST' and 'remove_image' in request.POST:
        if user_profile.profile_image:
            user_profile.profile_image.delete(save=True)

        messages.success(request, "Profile picture removed successfully!")
        return redirect('profile')

    # Upload or update profile picture
    if request.method == 'POST':
        form = ProfileImageForm(
            request.POST,
            request.FILES,
            instance=user_profile
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Profile picture updated successfully!")
            return redirect('profile')
    else:
        form = ProfileImageForm(instance=user_profile)

    return render(request, 'parking/profile.html', {
        'form': form,
        'user_profile': user_profile
    })
