from datetime import datetime, timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import (
    AttendanceLog,
    Booking,
    Complaint,
    ContactMessage,
    MembershipRequest,
    Review,
    Service,
    Staff,
    UserProfile,
    WaitlistEntry,
)
from .services import has_booking_overlap, parse_opening_hours, staff_queryset_for_service


class HoneypotFormMixin:
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    def clean_website(self):
        value = self.cleaned_data.get("website")
        if value:
            raise ValidationError(_("Spam detected."))
        return value


class MembershipRequestForm(HoneypotFormMixin, forms.ModelForm):
    class Meta:
        model = MembershipRequest
        fields = ("plan", "full_name", "phone_number", "email", "notes")
        labels = {
            "plan": _("Plan"),
            "full_name": _("Full name"),
            "phone_number": _("Phone number"),
            "email": _("Email"),
            "notes": _("Notes"),
        }


class BookingForm(forms.ModelForm):
    start_time = forms.ChoiceField(choices=())

    class Meta:
        model = Booking
        fields = (
            "service",
            "assigned_staff",
            "full_name",
            "phone_number",
            "email",
            "booking_date",
            "start_time",
            "notes",
        )
        labels = {
            "service": _("Service"),
            "assigned_staff": _("Staff"),
            "full_name": _("Full name"),
            "phone_number": _("Phone number"),
            "email": _("Email"),
            "booking_date": _("Booking date"),
            "start_time": _("Available time"),
            "notes": _("Notes"),
        }
        widgets = {
            "booking_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time", "step": 3600}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service"].queryset = Service.objects.filter(is_active=True, is_bookable=True)
        self.fields["assigned_staff"].queryset = Staff.objects.filter(is_active=True)
        self.fields["assigned_staff"].required = True
        self.fields["start_time"].choices = [("", _("Select an available time"))]
        posted_time = self.data.get(self.add_prefix("start_time")) if self.data else ""
        if posted_time:
            self.fields["start_time"].choices.append((posted_time, posted_time))
        if self.instance.pk and self.instance.start_time:
            value = self.instance.start_time.strftime("%H:%M")
            self.fields["start_time"].choices.append((value, value))

    def clean(self):
        cleaned = super().clean()
        service = cleaned.get("service")
        assigned_staff = cleaned.get("assigned_staff")
        booking_date = cleaned.get("booking_date")
        start_time = cleaned.get("start_time")
        if not service or not assigned_staff or not booking_date or not start_time:
            return cleaned
        if isinstance(start_time, str):
            start_time = datetime.strptime(start_time, "%H:%M").time()
            cleaned["start_time"] = start_time
        now = timezone.localtime()
        start_dt = timezone.make_aware(datetime.combine(booking_date, start_time))
        open_time, close_time = parse_opening_hours()
        end_dt = datetime.combine(booking_date, start_time) + timedelta(minutes=service.duration_minutes)
        end_time = end_dt.time()
        if start_dt <= now:
            raise ValidationError(_("Booking cannot be in the past."))
        if start_time < open_time or end_dt.date() != booking_date or end_time > close_time:
            raise ValidationError(_("Please choose a time during opening hours."))
        if not staff_queryset_for_service(service).filter(pk=assigned_staff.pk).exists():
            raise ValidationError(_("Please choose a staff member that can provide this service."))
        if has_booking_overlap(assigned_staff, booking_date, start_time, end_time, exclude_pk=self.instance.pk):
            raise ValidationError(_("This staff member is already booked for that slot."))
        cleaned["end_time"] = end_time
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.end_time = self.cleaned_data["end_time"]
        if commit:
            obj.save()
        return obj


class WaitlistEntryForm(forms.ModelForm):
    class Meta:
        model = WaitlistEntry
        fields = (
            "service",
            "preferred_staff",
            "full_name",
            "phone_number",
            "email",
            "requested_date",
            "requested_time",
        )
        labels = {
            "service": _("Service"),
            "preferred_staff": _("Preferred staff"),
            "full_name": _("Full name"),
            "phone_number": _("Phone number"),
            "email": _("Email"),
            "requested_date": _("Requested date"),
            "requested_time": _("Requested time"),
        }
        widgets = {
            "requested_date": forms.DateInput(attrs={"type": "date"}),
            "requested_time": forms.TimeInput(attrs={"type": "time", "step": 3600}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service"].queryset = Service.objects.filter(is_active=True, is_bookable=True)
        self.fields["preferred_staff"].queryset = Staff.objects.filter(is_active=True)


class ReviewForm(HoneypotFormMixin, forms.ModelForm):
    class Meta:
        model = Review
        fields = ("full_name", "rating_cleanliness", "rating_massage", "rating_gym", "rating_staff", "comment")
        labels = {
            "full_name": _("Full name"),
            "rating_cleanliness": _("Cleanliness rating"),
            "rating_massage": _("Massage rating"),
            "rating_gym": _("Gym rating"),
            "rating_staff": _("Staff rating"),
            "comment": _("Comment"),
        }


class ComplaintForm(HoneypotFormMixin, forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ("full_name", "phone_number", "email", "subject", "message")
        labels = {
            "full_name": _("Full name"),
            "phone_number": _("Phone number"),
            "email": _("Email"),
            "subject": _("Subject"),
            "message": _("Message"),
        }


class ContactMessageForm(HoneypotFormMixin, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("full_name", "email", "phone_number", "subject", "message")
        labels = {
            "full_name": _("Full name"),
            "email": _("Email"),
            "phone_number": _("Phone number"),
            "subject": _("Subject"),
            "message": _("Message"),
        }


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ("birth_date", "emergency_contact", "height_cm", "weight_kg", "goal", "avatar")
        labels = {
            "birth_date": _("Birth date"),
            "emergency_contact": _("Emergency contact"),
            "height_cm": _("Height"),
            "weight_kg": _("Weight"),
            "goal": _("Goal"),
            "avatar": _("Avatar"),
        }
        widgets = {"birth_date": forms.DateInput(attrs={"type": "date"})}


class AttendanceCheckInForm(forms.ModelForm):
    class Meta:
        model = AttendanceLog
        fields = ("user", "membership", "notes")
        labels = {"user": _("Member"), "membership": _("Membership"), "notes": _("Notes")}
