from datetime import datetime, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db.models import Avg, Count, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from .models import (
    AttendanceLog,
    Booking,
    Coupon,
    Membership,
    Notification,
    Payment,
    Review,
    Service,
    Staff,
)


def staff_queryset_for_service(service):
    if not service:
        return Staff.objects.none()
    service_map = {
        Service.Kind.MASSAGE: [Staff.StaffType.MASSAGE],
        Service.Kind.GYM: [Staff.StaffType.TRAINER, Staff.StaffType.GYM],
        Service.Kind.DRY_SAUNA: [Staff.StaffType.SAUNA],
        Service.Kind.STEAM_SAUNA: [Staff.StaffType.STEAM, Staff.StaffType.SAUNA],
        Service.Kind.STEAM_ROOM: [Staff.StaffType.STEAM],
        Service.Kind.TURKISH_BATH: [Staff.StaffType.SAUNA, Staff.StaffType.STEAM],
    }
    return Staff.objects.filter(staff_type__in=service_map.get(service.kind, []), is_active=True)


def available_staff_for_slot(booking_date, start_time, service=None):
    end_time = (
        datetime.combine(booking_date, start_time)
        + timedelta(minutes=service.duration_minutes if service else settings.BOOKING_SLOT_MINUTES)
    ).time()
    booked_ids = Booking.objects.filter(
        booking_date=booking_date,
        status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).values_list("assigned_staff_id", flat=True)
    base = staff_queryset_for_service(service) if service else Staff.objects.filter(is_active=True)
    return base.exclude(id__in=booked_ids).first()


def massage_service():
    return Service.objects.filter(kind=Service.Kind.MASSAGE, is_bookable=True, is_active=True).first()


def parse_opening_hours():
    return (
        datetime.strptime(settings.OPENING_TIME, "%H:%M").time(),
        datetime.strptime(settings.CLOSING_TIME, "%H:%M").time(),
    )


def booking_end_time(booking_date, start_time, service):
    return (datetime.combine(booking_date, start_time) + timedelta(minutes=service.duration_minutes)).time()


def has_booking_overlap(staff, booking_date, start_time, end_time, exclude_pk=None):
    qs = Booking.objects.filter(
        assigned_staff=staff,
        booking_date=booking_date,
        status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
        start_time__lt=end_time,
        end_time__gt=start_time,
    )
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs.exists()


def available_slots_for(service, staff, booking_date):
    open_time, close_time = parse_opening_hours()
    cursor = datetime.combine(booking_date, open_time)
    closing = datetime.combine(booking_date, close_time)
    now = timezone.localtime()
    slots = []
    while cursor + timedelta(minutes=service.duration_minutes) <= closing:
        start_time = cursor.time()
        end_time = (cursor + timedelta(minutes=service.duration_minutes)).time()
        starts_at = timezone.make_aware(datetime.combine(booking_date, start_time))
        if starts_at > now and not has_booking_overlap(staff, booking_date, start_time, end_time):
            slots.append({"value": start_time.strftime("%H:%M"), "label": start_time.strftime("%H:%M")})
        cursor += timedelta(minutes=settings.BOOKING_SLOT_MINUTES)
    return slots


def can_cancel_booking(booking):
    starts_at = timezone.make_aware(datetime.combine(booking.booking_date, booking.start_time))
    deadline = starts_at - timedelta(hours=settings.BOOKING_CANCELLATION_DEADLINE_HOURS)
    return timezone.now() <= deadline and booking.status in {Booking.Status.PENDING, Booking.Status.CONFIRMED}


def check_in_membership(membership, checked_in_by=None):
    today = timezone.localdate()
    if membership.status != Membership.Status.ACTIVE or not (membership.start_date <= today <= membership.end_date):
        raise ValidationError(_("Membership is not valid today."))
    window_start = timezone.now() - timedelta(minutes=settings.ATTENDANCE_DUPLICATE_WINDOW_MINUTES)
    existing = AttendanceLog.objects.filter(user=membership.user, checked_in_at__gte=window_start).first()
    if existing:
        return existing, False
    return AttendanceLog.objects.create(user=membership.user, membership=membership, checked_in_by=checked_in_by), True


def validate_coupon(code):
    if not code:
        return None
    try:
        coupon = Coupon.objects.get(code__iexact=code.strip())
    except Coupon.DoesNotExist as exc:
        raise ValidationError(_("Coupon does not exist.")) from exc
    if not coupon.is_valid_now():
        raise ValidationError(_("Coupon is not valid."))
    return coupon


def create_manual_payment(*, user=None, membership=None, booking=None, amount_tl=0, coupon_code=""):
    coupon = validate_coupon(coupon_code)
    if coupon:
        amount_tl = amount_tl * (100 - coupon.discount_percent) / 100
        coupon.used_count += 1
        coupon.save(update_fields=["used_count"])
    return Payment.objects.create(user=user, membership=membership, booking=booking, amount_tl=amount_tl, coupon=coupon)


def mark_payment_paid(payment):
    payment.status = Payment.Status.PAID
    payment.paid_at = timezone.now()
    payment.save(update_fields=["status", "paid_at"])
    return payment


def create_notification(event_type, recipient, subject, body, user=None, language="tr", related=None):
    notification = Notification.objects.create(
        user=user,
        event_type=event_type,
        recipient=recipient,
        subject=subject,
        body=body,
        language=language,
        related_model=related.__class__.__name__ if related else "",
        related_object_id=str(related.pk) if related else "",
    )
    preferences = getattr(user, "notification_preferences", None) if user else None
    if preferences and notification.event_type.startswith("booking") and not preferences.email_bookings:
        return notification
    if recipient:
        try:
            send_mail(subject, body, None, [recipient], fail_silently=False)
            notification.status = Notification.Status.SENT
            notification.sent_at = timezone.now()
        except Exception as exc:  # noqa: BLE001 - persisted for admin visibility.
            notification.status = Notification.Status.FAILED
            notification.error_message = str(exc)
        notification.save(update_fields=["status", "sent_at", "error_message"])
    return notification


def dashboard_metrics():
    reviews = Review.objects.filter(is_approved=True)
    bookings = Booking.objects.all()
    return {
        "total_bookings": bookings.count(),
        "month_bookings": bookings.filter(
            created_at__month=timezone.now().month, created_at__year=timezone.now().year
        ).count(),
        "today_bookings": bookings.filter(booking_date=timezone.localdate()).count(),
        "monthly_sales": Payment.objects.filter(
            status=Payment.Status.PAID, paid_at__month=timezone.now().month, paid_at__year=timezone.now().year
        ).aggregate(v=Sum("amount_tl"))["v"]
        or 0,
        "expiring_memberships": Membership.objects.filter(
            status=Membership.Status.ACTIVE, end_date__lte=timezone.localdate() + timezone.timedelta(days=14)
        ).count(),
        "status_counts": list(bookings.values("status").annotate(total=Count("id")).order_by("status")),
        "avg_cleanliness": reviews.aggregate(v=Avg("rating_cleanliness"))["v"] or 0,
        "avg_massage": reviews.aggregate(v=Avg("rating_massage"))["v"] or 0,
        "avg_gym": reviews.aggregate(v=Avg("rating_gym"))["v"] or 0,
        "avg_staff": reviews.aggregate(v=Avg("rating_staff"))["v"] or 0,
    }
