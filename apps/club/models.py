from datetime import datetime, timedelta
from uuid import uuid4

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from .validators import validate_image_upload


def dated_upload_path(instance, filename):
    return f"uploads/{instance.__class__.__name__.lower()}/{timezone.now():%Y/%m/%d}/{uuid4()}-{filename}"


class TranslatedFieldsMixin:
    def localized(self, field, language=None):
        language = (language or get_language() or "tr").split("-")[0]
        value = getattr(self, f"{field}_{language}", "")
        return value or getattr(self, f"{field}_tr", "") or getattr(self, f"{field}_en", "")


class SiteSetting(TranslatedFieldsMixin, models.Model):
    club_name = models.CharField(max_length=120, default="Aleef Döner & Aleef Kasap")
    address_tr = models.CharField(max_length=255)
    address_ar = models.CharField(max_length=255, blank=True)
    address_en = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=32)
    whatsapp_number = models.CharField(max_length=32)
    contact_email = models.EmailField(blank=True)
    trendyol_url = models.URLField(blank=True)
    migros_yemek_url = models.URLField(blank=True)
    yemeksepeti_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    google_maps_embed_api_key = models.CharField(max_length=255, blank=True)
    google_maps_place_or_query = models.CharField(max_length=255, blank=True)
    opening_time = models.TimeField(default="10:00")
    closing_time = models.TimeField(default="22:00")
    logo = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    hero_title_tr = models.CharField(max_length=160)
    hero_title_ar = models.CharField(max_length=160, blank=True)
    hero_title_en = models.CharField(max_length=160, blank=True)
    hero_subtitle_tr = models.TextField(blank=True)
    hero_subtitle_ar = models.TextField(blank=True)
    hero_subtitle_en = models.TextField(blank=True)
    footer_text_tr = models.CharField(max_length=255, blank=True)
    footer_text_ar = models.CharField(max_length=255, blank=True)
    footer_text_en = models.CharField(max_length=255, blank=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.club_name


class ThemeSetting(models.Model):
    primary_color = models.CharField(max_length=16, default="#f97316")
    secondary_color = models.CharField(max_length=16, default="#111111")
    accent_color = models.CharField(max_length=16, default="#ffffff")
    allow_extra_public_sections = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def __str__(self):
        return "Theme settings"


class ExternalOrderChannel(models.Model):
    class Channel(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"
        TRENDYOL = "trendyol", "Trendyol Yemek"
        MIGROS = "migros", "Migros Yemek"
        YEMEKSEPETI = "yemeksepeti", "Yemeksepeti"

    channel = models.CharField(max_length=32, choices=Channel.choices, unique=True)
    label_tr = models.CharField(max_length=80)
    label_ar = models.CharField(max_length=80, blank=True)
    label_en = models.CharField(max_length=80, blank=True)
    url = models.URLField(blank=True)
    is_enabled = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "channel")

    def __str__(self):
        return self.label_tr


class MenuSection(TranslatedFieldsMixin, models.Model):
    slug = models.SlugField(unique=True)
    title_tr = models.CharField(max_length=120)
    title_ar = models.CharField(max_length=120, blank=True)
    title_en = models.CharField(max_length=120, blank=True)
    description_tr = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    is_default = models.BooleanField(default=True)
    is_visible = models.BooleanField(default=True)
    show_on_homepage = models.BooleanField(default=True)
    show_on_menu_page = models.BooleanField(default=True)
    show_on_shawarma_page = models.BooleanField(default=False)
    show_on_grills_page = models.BooleanField(default=False)
    show_on_raw_meat_page = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "title_tr")
        verbose_name = "Menu Section"
        verbose_name_plural = "Menu Sections"

    def __str__(self):
        return self.title_tr


class MenuGroup(TranslatedFieldsMixin, models.Model):
    section = models.ForeignKey(MenuSection, on_delete=models.CASCADE, related_name="groups")
    slug = models.SlugField()
    title_tr = models.CharField(max_length=120)
    title_ar = models.CharField(max_length=120, blank=True)
    title_en = models.CharField(max_length=120, blank=True)
    description_tr = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    is_visible = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "title_tr")
        unique_together = ("section", "slug")
        verbose_name = "Menu Group"
        verbose_name_plural = "Menu Groups"

    def __str__(self):
        return f"{self.section} / {self.title_tr}"


class ProductImage(TranslatedFieldsMixin, models.Model):
    title_tr = models.CharField(max_length=120, blank=True)
    title_ar = models.CharField(max_length=120, blank=True)
    title_en = models.CharField(max_length=120, blank=True)
    image = models.ImageField(upload_to=dated_upload_path, validators=[validate_image_upload])
    alt_text_tr = models.CharField(max_length=160, blank=True)
    alt_text_ar = models.CharField(max_length=160, blank=True)
    alt_text_en = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Media Image"
        verbose_name_plural = "Media"

    def __str__(self):
        return self.title_tr or self.image.name


class Product(TranslatedFieldsMixin, models.Model):
    class UnitType(models.TextChoices):
        PIECE = "piece", _("Piece")
        GRAM = "g", _("Gram")
        KILOGRAM = "kg", _("Kilogram")
        PLATE = "plate", _("Plate")
        MENU = "menu", _("Menu")
        SANDWICH = "sandwich", _("Sandwich")
        WRAP = "wrap", _("Wrap")
        OTHER = "other", _("Other")

    internal_name = models.CharField(max_length=160)
    slug = models.SlugField()
    section = models.ForeignKey(MenuSection, on_delete=models.PROTECT, related_name="products")
    group = models.ForeignKey(MenuGroup, on_delete=models.PROTECT, related_name="products")
    sku = models.CharField(max_length=64, blank=True)
    name_tr = models.CharField(max_length=160)
    name_ar = models.CharField(max_length=160, blank=True)
    name_en = models.CharField(max_length=160, blank=True)
    short_description_tr = models.TextField(blank=True)
    short_description_ar = models.TextField(blank=True)
    short_description_en = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=8, default="TRY")
    unit_type = models.CharField(max_length=24, choices=UnitType.choices, default=UnitType.OTHER)
    unit_value = models.CharField(max_length=40, blank=True)
    unit_label_tr = models.CharField(max_length=80, blank=True)
    unit_label_ar = models.CharField(max_length=80, blank=True)
    unit_label_en = models.CharField(max_length=80, blank=True)
    image = models.ForeignKey(ProductImage, on_delete=models.SET_NULL, null=True, blank=True)
    image_alt_tr = models.CharField(max_length=160, blank=True)
    image_alt_ar = models.CharField(max_length=160, blank=True)
    image_alt_en = models.CharField(max_length=160, blank=True)
    is_available = models.BooleanField(default=True)
    is_visible = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_spicy = models.BooleanField(default=False)
    badge_tr = models.CharField(max_length=60, blank=True)
    badge_ar = models.CharField(max_length=60, blank=True)
    badge_en = models.CharField(max_length=60, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    notes_internal = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("group__display_order", "sort_order", "name_tr")
        unique_together = ("group", "slug")
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def __str__(self):
        return self.internal_name

    def save(self, *args, **kwargs):
        # A product's section always follows its selected group. This keeps
        # admin moves consistent even when products are edited in bulk.
        if self.group_id:
            self.section_id = self.group.section_id
        super().save(*args, **kwargs)

    @property
    def price_display(self):
        value = int(self.base_price) if self.base_price == int(self.base_price) else self.base_price
        return f"{value} ₺"


class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    label_tr = models.CharField(max_length=120)
    label_ar = models.CharField(max_length=120, blank=True)
    label_en = models.CharField(max_length=120, blank=True)
    price_delta = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_available = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "label_tr")

    def __str__(self):
        return self.label_tr


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=80)
    object_label = models.CharField(max_length=180)
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.action}: {self.object_label}"


class Staff(TranslatedFieldsMixin, models.Model):
    class StaffType(models.TextChoices):
        MASSAGE = "massage", _("Massage")
        TRAINER = "trainer", _("Trainer")
        SAUNA = "sauna", _("Sauna")
        STEAM = "steam", _("Steam room")
        GYM = "gym", _("Gym")
        CLEANING = "cleaning", _("Cleaning")
        RECEPTION = "reception", _("Reception")
        MANAGEMENT = "management", _("Management")

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    display_name = models.CharField(max_length=120)
    staff_type = models.CharField(max_length=32, choices=StaffType.choices)
    is_active = models.BooleanField(default=True)
    bio_tr = models.TextField(blank=True)
    bio_en = models.TextField(blank=True)
    contact_note = models.CharField(max_length=120, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "display_name")

    def __str__(self):
        return self.display_name


class Trainer(models.Model):
    staff = models.OneToOneField(Staff, on_delete=models.CASCADE, related_name="trainer_profile")
    specialties = models.CharField(max_length=180, blank=True)
    certifications = models.CharField(max_length=180, blank=True)
    years_experience = models.PositiveSmallIntegerField(default=0)
    photo = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ("staff__display_order", "staff__display_name")

    def __str__(self):
        return self.staff.display_name


class MembershipPlan(TranslatedFieldsMixin, models.Model):
    name_tr = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    description_tr = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    price_tl = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(1)])
    duration_days = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "price_tl")

    def __str__(self):
        return self.name_tr


class PackageFeature(TranslatedFieldsMixin, models.Model):
    plan = models.ForeignKey(MembershipPlan, on_delete=models.CASCADE, related_name="features")
    title_tr = models.CharField(max_length=140)
    title_en = models.CharField(max_length=140, blank=True)
    is_highlighted = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "title_tr")

    def __str__(self):
        return self.title_tr


class MembershipRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new", _("New")
        CONTACTED = "contacted", _("Contacted")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")

    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT)
    full_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=32)
    email = models.EmailField(blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.NEW, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} - {self.plan}"


class Membership(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        EXPIRED = "expired", _("Expired")
        SUSPENDED = "suspended", _("Suspended")
        CANCELLED = "cancelled", _("Cancelled")
        PENDING = "pending_activation", _("Pending Activation")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    membership_plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT)
    reference_code = models.CharField(max_length=24, unique=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end_date__gt=models.F("start_date")), name="membership_end_after_start")
        ]

    def save(self, *args, **kwargs):
        if not self.reference_code:
            self.reference_code = f"EMF-{uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.reference_code

    @property
    def days_remaining(self):
        return max((self.end_date - timezone.localdate()).days, 0)

    @property
    def is_valid_today(self):
        today = timezone.localdate()
        return self.status == self.Status.ACTIVE and self.start_date <= today <= self.end_date


class Service(TranslatedFieldsMixin, models.Model):
    class Kind(models.TextChoices):
        MASSAGE = "massage", _("Massage")
        STEAM_SAUNA = "steam_sauna", _("Steam Sauna")
        DRY_SAUNA = "dry_sauna", _("Dry Sauna")
        GYM = "gym", _("Gym")
        STEAM_ROOM = "steam_room", _("Steam room")
        TURKISH_BATH = "turkish_bath", _("Turkish bath")

    title_tr = models.CharField(max_length=120)
    title_en = models.CharField(max_length=120, blank=True)
    description_tr = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    kind = models.CharField(max_length=32, choices=Kind.choices)
    price_tl = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    duration_minutes = models.PositiveIntegerField(default=60, validators=[MinValueValidator(15)])
    is_bookable = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "title_tr")

    def __str__(self):
        return self.title_tr


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        CONFIRMED = "confirmed", _("Confirmed")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    assigned_staff = models.ForeignKey(Staff, on_delete=models.PROTECT)
    full_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=32)
    email = models.EmailField(blank=True)
    booking_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["assigned_staff", "booking_date", "status"])]
        constraints = [
            models.UniqueConstraint(fields=["assigned_staff", "booking_date", "start_time"], name="unique_staff_slot"),
            models.CheckConstraint(condition=Q(end_time__gt=models.F("start_time")), name="booking_end_after_start"),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.service_id and not self.service.is_bookable:
            raise ValidationError(_("This service is not available for online booking."))
        if self.service_id and self.assigned_staff_id:
            from .services import staff_queryset_for_service

            if not staff_queryset_for_service(self.service).filter(pk=self.assigned_staff_id).exists():
                raise ValidationError(_("Please choose a staff member that can provide this service."))
        now = timezone.localtime()
        if self.booking_date < now.date() or (self.booking_date == now.date() and self.start_time <= now.time()):
            raise ValidationError(_("Booking cannot be in the past."))
        if self.booking_date and self.start_time and self.end_time:
            open_time = datetime.strptime(settings.OPENING_TIME, "%H:%M").time()
            close_time = datetime.strptime(settings.CLOSING_TIME, "%H:%M").time()
            end_dt = datetime.combine(self.booking_date, self.end_time)
            if self.end_time <= self.start_time:
                end_dt += timedelta(days=1)
            if self.start_time < open_time or end_dt.date() != self.booking_date or self.end_time > close_time:
                raise ValidationError(_("Please choose a time during opening hours."))
        if self.booking_date and self.start_time and self.end_time and self.assigned_staff_id:
            conflicts = Booking.objects.filter(
                assigned_staff=self.assigned_staff,
                booking_date=self.booking_date,
                status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            )
            if self.pk:
                conflicts = conflicts.exclude(pk=self.pk)
            if conflicts.exists():
                raise ValidationError(_("This staff member has an overlapping booking."))

    def set_end_time(self):
        start = datetime.combine(self.booking_date, self.start_time)
        minutes = self.service.duration_minutes if self.service_id else settings.BOOKING_SLOT_MINUTES
        self.end_time = (start + timedelta(minutes=minutes)).time()

    def save(self, *args, **kwargs):
        if not self.end_time:
            self.set_end_time()
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.full_name} {self.booking_date} {self.start_time}"


class WaitlistEntry(models.Model):
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    preferred_staff = models.ForeignKey(Staff, on_delete=models.SET_NULL, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    full_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=32)
    email = models.EmailField(blank=True)
    requested_date = models.DateField()
    requested_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.full_name} - {self.service}"


class ClassSession(models.Model):
    title_tr = models.CharField(max_length=140)
    title_en = models.CharField(max_length=140, blank=True)
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=12)
    room = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("starts_at",)

    def __str__(self):
        return self.title_tr


class Facility(TranslatedFieldsMixin, models.Model):
    name_tr = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("display_order", "name_tr")

    def __str__(self):
        return self.name_tr

    @property
    def last_cleaning(self):
        return self.cleaning_logs.order_by("-cleaned_at").first()


class CleaningLog(models.Model):
    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name="cleaning_logs")
    cleaned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    cleaned_at = models.DateTimeField(default=timezone.now, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-cleaned_at",)

    def __str__(self):
        return f"{self.facility} {self.cleaned_at:%Y-%m-%d %H:%M}"


class Drink(TranslatedFieldsMixin, models.Model):
    name_tr = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    description_tr = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    price_tl = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(1)])
    image = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    is_available = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("display_order", "name_tr")

    def __str__(self):
        return self.name_tr


class Branch(TranslatedFieldsMixin, models.Model):
    name_tr = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    address_tr = models.CharField(max_length=255)
    address_en = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=32, blank=True)
    map_embed_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "name_tr")

    def __str__(self):
        return self.name_tr


class WorkingHour(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, _("Monday")
        TUESDAY = 1, _("Tuesday")
        WEDNESDAY = 2, _("Wednesday")
        THURSDAY = 3, _("Thursday")
        FRIDAY = 4, _("Friday")
        SATURDAY = 5, _("Saturday")
        SUNDAY = 6, _("Sunday")

    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="working_hours")
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    opens_at = models.TimeField()
    closes_at = models.TimeField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ("branch", "weekday")
        unique_together = ("branch", "weekday")

    def __str__(self):
        return f"{self.branch} - {self.get_weekday_display()}"


class GalleryImage(TranslatedFieldsMixin, models.Model):
    title_tr = models.CharField(max_length=120)
    title_en = models.CharField(max_length=120, blank=True)
    caption_tr = models.TextField(blank=True)
    caption_en = models.TextField(blank=True)
    image = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    category = models.CharField(max_length=80, blank=True)
    alt_text_tr = models.CharField(max_length=160)
    alt_text_en = models.CharField(max_length=160, blank=True)
    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("display_order", "-created_at")

    def __str__(self):
        return self.title_tr


class BeforeAfterImage(TranslatedFieldsMixin, models.Model):
    title_tr = models.CharField(max_length=140)
    title_en = models.CharField(max_length=140, blank=True)
    before_image = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    after_image = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    story_tr = models.TextField(blank=True)
    story_en = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "title_tr")

    def __str__(self):
        return self.title_tr


class Equipment(TranslatedFieldsMixin, models.Model):
    name_tr = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    category = models.CharField(max_length=80, blank=True)
    description_tr = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    image = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "name_tr")

    def __str__(self):
        return self.name_tr


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    full_name = models.CharField(max_length=120)
    rating_cleanliness = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    rating_massage = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    rating_gym = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    rating_staff = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    comment = models.TextField(blank=True)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name


class BlogPost(TranslatedFieldsMixin, models.Model):
    title_tr = models.CharField(max_length=180)
    title_en = models.CharField(max_length=180, blank=True)
    slug = models.SlugField(unique=True)
    excerpt_tr = models.TextField(blank=True)
    excerpt_en = models.TextField(blank=True)
    body_tr = models.TextField()
    body_en = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-published_at",)

    def __str__(self):
        return self.title_tr


class Offer(TranslatedFieldsMixin, models.Model):
    title_tr = models.CharField(max_length=160)
    title_en = models.CharField(max_length=160, blank=True)
    description_tr = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    discount_percent = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("-starts_at",)

    def __str__(self):
        return self.title_tr


class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True)
    description = models.CharField(max_length=180, blank=True)
    discount_percent = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    max_uses = models.PositiveIntegerField(default=100)
    used_count = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code

    def is_valid_now(self):
        now = timezone.now()
        return self.is_active and self.valid_from <= now <= self.valid_until and self.used_count < self.max_uses


class Payment(models.Model):
    class Provider(models.TextChoices):
        STRIPE = "stripe", "Stripe"
        IYZICO = "iyzico", "iyzico"
        PAYTR = "paytr", "PayTR"
        CASH = "cash", _("Cash")

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PAID = "paid", _("Paid")
        FAILED = "failed", _("Failed")
        REFUNDED = "refunded", _("Refunded")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    membership = models.ForeignKey(Membership, on_delete=models.SET_NULL, null=True, blank=True)
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, null=True, blank=True)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    amount_tl = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    provider = models.CharField(max_length=24, choices=Provider.choices, default=Provider.CASH)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    external_reference = models.CharField(max_length=120, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.amount_tl} TL - {self.status}"


class LoyaltyTransaction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loyalty_transactions")
    points = models.IntegerField()
    reason = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.user} {self.points}"


class AttendanceLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_logs")
    membership = models.ForeignKey(Membership, on_delete=models.SET_NULL, null=True, blank=True)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="checkins_performed"
    )
    checked_in_at = models.DateTimeField(default=timezone.now, db_index=True)
    source = models.CharField(max_length=40, default="qr")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-checked_in_at",)

    def __str__(self):
        return f"{self.user} - {self.checked_in_at:%Y-%m-%d %H:%M}"


class ContactMessage(models.Model):
    full_name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(max_length=32, blank=True)
    subject = models.CharField(max_length=160)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.subject


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    birth_date = models.DateField(null=True, blank=True)
    emergency_contact = models.CharField(max_length=120, blank=True)
    height_cm = models.PositiveIntegerField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    goal = models.CharField(max_length=180, blank=True)
    avatar = models.ImageField(upload_to=dated_upload_path, blank=True, validators=[validate_image_upload])

    def __str__(self):
        return str(self.user)


class NotificationPreference(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_preferences"
    )
    email_bookings = models.BooleanField(default=True)
    email_membership_expiry = models.BooleanField(default=True)
    whatsapp_bookings = models.BooleanField(default=False)
    whatsapp_marketing = models.BooleanField(default=False)

    def __str__(self):
        return str(self.user)


class Complaint(models.Model):
    class Status(models.TextChoices):
        NEW = "new", _("New")
        IN_PROGRESS = "in_progress", _("In progress")
        RESOLVED = "resolved", _("Resolved")
        CLOSED = "closed", _("Closed")

    full_name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    subject = models.CharField(max_length=160)
    message = models.TextField()
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.NEW, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.subject


class Notification(models.Model):
    class Channel(models.TextChoices):
        EMAIL = "email", _("Email")
        SYSTEM = "system", _("System")

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        SENT = "sent", _("Sent")
        FAILED = "failed", _("Failed")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    event_type = models.CharField(max_length=80)
    channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.EMAIL)
    language = models.CharField(max_length=8, default="tr")
    subject = models.CharField(max_length=160)
    body = models.TextField()
    recipient = models.CharField(max_length=160)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    related_model = models.CharField(max_length=80, blank=True)
    related_object_id = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    def __str__(self):
        return f"{self.event_type} -> {self.recipient}"


class FAQItem(TranslatedFieldsMixin, models.Model):
    question_tr = models.CharField(max_length=180)
    question_en = models.CharField(max_length=180, blank=True)
    answer_tr = models.TextField()
    answer_en = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("display_order",)

    def __str__(self):
        return self.question_tr
