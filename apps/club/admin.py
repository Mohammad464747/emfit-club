from django.contrib import admin

from .models import (
    AttendanceLog,
    BeforeAfterImage,
    BlogPost,
    Booking,
    Branch,
    ClassSession,
    CleaningLog,
    Complaint,
    ContactMessage,
    Coupon,
    Drink,
    Equipment,
    Facility,
    FAQItem,
    GalleryImage,
    LoyaltyTransaction,
    Membership,
    MembershipPlan,
    MembershipRequest,
    Notification,
    NotificationPreference,
    Offer,
    PackageFeature,
    Payment,
    Review,
    Service,
    SiteSetting,
    Staff,
    Trainer,
    UserProfile,
    WaitlistEntry,
    WorkingHour,
)

admin.site.site_header = "Emfit Club Yönetim Paneli"
admin.site.site_title = "Emfit Club Admin"
admin.site.index_title = "Kolay Yönetim"


class PackageFeatureInline(admin.TabularInline):
    model = PackageFeature
    extra = 1


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("club_name", "phone_number", "whatsapp_number", "opening_time", "closing_time")

    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ("display_name", "staff_type", "is_active", "display_order")
    list_filter = ("staff_type", "is_active")
    search_fields = ("display_name", "bio_tr", "bio_en")
    ordering = ("display_order",)


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ("staff", "specialties", "years_experience", "is_featured")
    list_filter = ("is_featured",)
    search_fields = ("staff__display_name", "specialties", "certifications")


@admin.register(MembershipPlan)
class MembershipPlanAdmin(admin.ModelAdmin):
    list_display = ("name_tr", "price_tl", "duration_days", "is_active", "display_order")
    list_filter = ("is_active",)
    search_fields = ("name_tr", "name_en")
    inlines = [PackageFeatureInline]


@admin.register(MembershipRequest)
class MembershipRequestAdmin(admin.ModelAdmin):
    list_display = ("full_name", "plan", "phone_number", "status", "created_at")
    list_filter = ("status", "plan", "created_at")
    search_fields = ("full_name", "phone_number", "email")
    readonly_fields = ("created_at",)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("reference_code", "user", "membership_plan", "status", "start_date", "end_date")
    list_filter = ("status", "membership_plan")
    search_fields = ("reference_code", "user__username", "user__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "kind", "price_tl", "duration_minutes", "is_bookable", "is_active", "display_order")
    list_filter = ("kind", "is_bookable", "is_active")
    search_fields = ("title_tr", "title_en")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("full_name", "service", "assigned_staff", "booking_date", "start_time", "status")
    list_filter = ("status", "assigned_staff", "booking_date")
    search_fields = ("full_name", "phone_number", "email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "service", "preferred_staff", "requested_date", "requested_time", "is_active")
    list_filter = ("is_active", "service", "requested_date")
    search_fields = ("full_name", "phone_number", "email")


@admin.register(ClassSession)
class ClassSessionAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "trainer", "starts_at", "ends_at", "capacity", "is_active")
    list_filter = ("is_active", "starts_at")
    search_fields = ("title_tr", "trainer__staff__display_name")


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ("name_tr", "is_active", "display_order")
    list_filter = ("is_active",)
    search_fields = ("name_tr", "name_en")


@admin.register(CleaningLog)
class CleaningLogAdmin(admin.ModelAdmin):
    list_display = ("facility", "cleaned_by", "cleaned_at", "created_at")
    list_filter = ("facility", "cleaned_at")
    search_fields = ("facility__name_tr", "notes")


@admin.register(Drink)
class DrinkAdmin(admin.ModelAdmin):
    list_display = ("name_tr", "price_tl", "is_available", "display_order")
    list_filter = ("is_available",)
    search_fields = ("name_tr", "name_en")


class WorkingHourInline(admin.TabularInline):
    model = WorkingHour
    extra = 1


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name_tr", "phone_number", "is_active", "display_order")
    list_filter = ("is_active",)
    search_fields = ("name_tr", "address_tr")
    inlines = [WorkingHourInline]


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "category", "is_featured", "display_order", "created_at")
    list_filter = ("category", "is_featured")
    search_fields = ("title_tr", "title_en", "caption_tr", "caption_en")


@admin.register(BeforeAfterImage)
class BeforeAfterImageAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "is_featured", "display_order")
    list_filter = ("is_featured",)
    search_fields = ("title_tr", "story_tr")


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("name_tr", "category", "is_active", "display_order")
    list_filter = ("category", "is_active")
    search_fields = ("name_tr", "description_tr")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("full_name", "rating_cleanliness", "rating_massage", "rating_gym", "rating_staff", "is_approved")
    list_filter = ("is_approved", "created_at")
    search_fields = ("full_name", "comment")
    actions = ["approve_reviews"]

    @admin.action(description="Approve selected reviews")
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "slug", "is_published", "published_at")
    list_filter = ("is_published", "published_at")
    search_fields = ("title_tr", "body_tr")
    prepopulated_fields = {"slug": ("title_tr",)}


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "discount_percent", "starts_at", "ends_at", "is_active")
    list_filter = ("is_active", "starts_at")
    search_fields = ("title_tr", "description_tr")


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_percent", "used_count", "max_uses", "is_active", "valid_until")
    list_filter = ("is_active", "valid_until")
    search_fields = ("code",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("user", "amount_tl", "provider", "status", "created_at")
    list_filter = ("provider", "status", "created_at")
    search_fields = ("user__username", "external_reference")
    readonly_fields = ("created_at",)


@admin.register(LoyaltyTransaction)
class LoyaltyTransactionAdmin(admin.ModelAdmin):
    list_display = ("user", "points", "reason", "created_at")
    search_fields = ("user__username", "reason")


@admin.register(AttendanceLog)
class AttendanceLogAdmin(admin.ModelAdmin):
    list_display = ("user", "membership", "checked_in_by", "checked_in_at", "source")
    list_filter = ("source", "checked_in_at")
    search_fields = ("user__username", "membership__reference_code")


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("subject", "full_name", "status", "created_at", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("subject", "full_name", "message")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "full_name", "email", "is_resolved", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("subject", "full_name", "message")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("event_type", "recipient", "channel", "language", "status", "created_at")
    list_filter = ("event_type", "channel", "status", "language")
    search_fields = ("subject", "recipient", "body")
    readonly_fields = ("created_at", "sent_at")


@admin.register(FAQItem)
class FAQItemAdmin(admin.ModelAdmin):
    list_display = ("question_tr", "is_active", "display_order")
    list_filter = ("is_active",)
    search_fields = ("question_tr", "question_en", "answer_tr", "answer_en")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "height_cm", "weight_kg", "goal")
    search_fields = ("user__username", "goal")


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "email_bookings", "email_membership_expiry", "whatsapp_bookings", "whatsapp_marketing")
