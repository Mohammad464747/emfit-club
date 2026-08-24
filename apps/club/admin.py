from django.contrib import admin, messages
from django.contrib.auth.models import Group
from django.utils.html import format_html

from .models import (
    ExternalOrderChannel,
    MenuGroup,
    MenuSection,
    Product,
    ProductImage,
    ProductVariant,
    SiteSetting,
    ThemeSetting,
)


admin.site.site_header = "Aleef Menu Admin"
admin.site.site_title = "Aleef Admin"
admin.site.index_title = "Menu Management"

try:
    admin.site.unregister(Group)
except admin.sites.NotRegistered:
    pass


_default_each_context = admin.site.each_context


def aleef_each_context(request):
    context = _default_each_context(request)
    context.update(
        {
            "menu_section_count": MenuSection.objects.count(),
            "menu_group_count": MenuGroup.objects.count(),
            "menu_product_count": Product.objects.count(),
            "hidden_product_count": Product.objects.filter(is_visible=False).count(),
            "unavailable_product_count": Product.objects.filter(is_available=False).count(),
            "menu_media_count": ProductImage.objects.count(),
        }
    )
    return context


admin.site.each_context = aleef_each_context


class MenuGroupInline(admin.TabularInline):
    model = MenuGroup
    extra = 0
    fields = ("title_tr", "title_ar", "title_en", "slug", "is_visible", "display_order")
    ordering = ("display_order",)
    show_change_link = True


@admin.register(MenuSection)
class MenuSectionAdmin(admin.ModelAdmin):
    list_display = (
        "title_tr",
        "slug",
        "placement_summary",
        "is_visible",
        "display_order",
    )
    list_editable = ("is_visible", "display_order")
    list_filter = (
        "is_visible",
        "show_on_homepage",
        "show_on_menu_page",
        "show_on_shawarma_page",
        "show_on_grills_page",
        "show_on_raw_meat_page",
    )
    search_fields = ("title_tr", "title_ar", "title_en", "slug")
    prepopulated_fields = {"slug": ("title_tr",)}
    ordering = ("display_order", "title_tr")
    inlines = (MenuGroupInline,)
    fieldsets = (
        ("Basic", {"fields": ("slug", "is_visible", "display_order")}),
        ("Names", {"fields": ("title_ar", "title_tr", "title_en")}),
        ("Descriptions", {"fields": ("description_ar", "description_tr", "description_en")}),
        (
            "Where this section appears",
            {
                "fields": (
                    "show_on_homepage",
                    "show_on_menu_page",
                    "show_on_shawarma_page",
                    "show_on_grills_page",
                    "show_on_raw_meat_page",
                )
            },
        ),
    )

    @admin.display(description="Appears on")
    def placement_summary(self, obj):
        labels = []
        if obj.show_on_homepage:
            labels.append("Home")
        if obj.show_on_menu_page:
            labels.append("Menu")
        if obj.show_on_shawarma_page:
            labels.append("Shawarma")
        if obj.show_on_grills_page:
            labels.append("Grills")
        if obj.show_on_raw_meat_page:
            labels.append("Raw Meat")
        return ", ".join(labels) or "Hidden from public placements"

    def delete_model(self, request, obj):
        if obj.groups.exists() or obj.products.exists():
            self.message_user(
                request,
                "This section still contains groups or products. Move or delete them first.",
                level=messages.ERROR,
            )
            return
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        blocked = queryset.filter(groups__isnull=False).distinct()
        safe = queryset.exclude(pk__in=blocked.values("pk"))
        if blocked.exists():
            self.message_user(
                request,
                "Some sections were not deleted because they contain groups or products.",
                level=messages.ERROR,
            )
        super().delete_queryset(request, safe)


@admin.register(MenuGroup)
class MenuGroupAdmin(admin.ModelAdmin):
    list_display = ("title_tr", "section", "product_count", "is_visible", "display_order")
    list_editable = ("is_visible", "display_order")
    list_filter = ("section", "is_visible")
    search_fields = ("title_tr", "title_ar", "title_en", "slug", "section__title_tr")
    prepopulated_fields = {"slug": ("title_tr",)}
    ordering = ("section__display_order", "display_order", "title_tr")
    list_select_related = ("section",)
    fieldsets = (
        ("Basic", {"fields": ("section", "slug", "is_visible", "display_order")}),
        ("Names", {"fields": ("title_ar", "title_tr", "title_en")}),
        ("Descriptions", {"fields": ("description_ar", "description_tr", "description_en")}),
    )

    @admin.display(description="Products")
    def product_count(self, obj):
        return obj.products.count()

    def delete_model(self, request, obj):
        if obj.products.exists():
            self.message_user(
                request,
                "This group still contains products. Move or delete them first.",
                level=messages.ERROR,
            )
            return
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        blocked = queryset.filter(products__isnull=False).distinct()
        safe = queryset.exclude(pk__in=blocked.values("pk"))
        if blocked.exists():
            self.message_user(
                request,
                "Some groups were not deleted because they contain products.",
                level=messages.ERROR,
            )
        super().delete_queryset(request, safe)


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = ("label_ar", "label_tr", "label_en", "price_delta", "is_available", "display_order")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "thumbnail",
        "internal_name",
        "section_display",
        "group",
        "base_price",
        "is_available",
        "is_visible",
        "is_featured",
        "sort_order",
    )
    list_editable = ("base_price", "is_available", "is_visible", "is_featured", "sort_order")
    list_filter = ("section", "group", "is_available", "is_visible", "is_featured", "is_spicy")
    search_fields = ("internal_name", "name_tr", "name_ar", "name_en", "sku")
    prepopulated_fields = {"slug": ("internal_name",)}
    readonly_fields = ("created_at", "updated_at", "section_display")
    ordering = ("section__display_order", "group__display_order", "sort_order", "name_tr")
    list_select_related = ("section", "group", "image")
    list_per_page = 50
    save_on_top = True
    actions = ("make_available", "make_unavailable", "show_products", "hide_products")
    inlines = (ProductVariantInline,)
    fieldsets = (
        (
            "Basic",
            {
                "fields": (
                    "internal_name",
                    "slug",
                    "sku",
                    "section_display",
                    "group",
                    "base_price",
                    "currency",
                    "unit_type",
                    "unit_value",
                    "image",
                    "is_available",
                    "is_visible",
                    "is_featured",
                    "is_spicy",
                    "sort_order",
                )
            },
        ),
        (
            "Translations",
            {
                "fields": (
                    "name_ar",
                    "name_tr",
                    "name_en",
                    "short_description_ar",
                    "short_description_tr",
                    "short_description_en",
                    "unit_label_ar",
                    "unit_label_tr",
                    "unit_label_en",
                    "image_alt_ar",
                    "image_alt_tr",
                    "image_alt_en",
                    "badge_ar",
                    "badge_tr",
                    "badge_en",
                )
            },
        ),
        ("Internal notes", {"fields": ("notes_internal",), "classes": ("collapse",)}),
        ("Dates", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    @admin.display(description="Image")
    def thumbnail(self, obj):
        if obj.image and obj.image.image:
            return format_html('<img src="{}" style="width:42px;height:42px;object-fit:cover;border-radius:6px;">', obj.image.image.url)
        return format_html('<span style="display:inline-block;width:42px;height:42px;border-radius:6px;background:#fff7ed;border:1px solid #fed7aa;"></span>')

    @admin.display(description="Section", ordering="section__display_order")
    def section_display(self, obj):
        return obj.section if obj else "Choose a group; section will follow it."

    @admin.action(description="Mark selected products as available")
    def make_available(self, request, queryset):
        queryset.update(is_available=True)

    @admin.action(description="Mark selected products as unavailable")
    def make_unavailable(self, request, queryset):
        queryset.update(is_available=False)

    @admin.action(description="Show selected products on the menu")
    def show_products(self, request, queryset):
        queryset.update(is_visible=True)

    @admin.action(description="Hide selected products from the menu")
    def hide_products(self, request, queryset):
        queryset.update(is_visible=False)


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("club_name", "phone_number", "whatsapp_number")
    fieldsets = (
        ("Restaurant", {"fields": ("club_name", "logo")}),
        ("Contact", {"fields": ("phone_number", "whatsapp_number", "address_ar", "address_tr", "address_en")}),
        ("Order links", {"fields": ("trendyol_url", "migros_yemek_url", "yemeksepeti_url", "instagram_url")}),
        ("Map", {"fields": ("google_maps_place_or_query",)}),
        ("Hero", {"fields": ("hero_title_ar", "hero_title_tr", "hero_title_en", "hero_subtitle_ar", "hero_subtitle_tr", "hero_subtitle_en")}),
        ("Footer", {"fields": ("footer_text_ar", "footer_text_tr", "footer_text_en")}),
    )

    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()


@admin.register(ThemeSetting)
class ThemeSettingAdmin(admin.ModelAdmin):
    list_display = ("primary_color", "secondary_color", "accent_color", "allow_extra_public_sections")

    def has_add_permission(self, request):
        return not ThemeSetting.objects.exists()


@admin.register(ExternalOrderChannel)
class ExternalOrderChannelAdmin(admin.ModelAdmin):
    list_display = ("channel", "label_tr", "url", "is_enabled", "display_order")
    list_editable = ("url", "is_enabled", "display_order")
    list_filter = ("is_enabled",)
    search_fields = ("label_ar", "label_tr", "label_en", "url")
    fieldsets = (
        ("Basic", {"fields": ("channel", "url", "is_enabled", "display_order")}),
        ("Labels", {"fields": ("label_ar", "label_tr", "label_en")}),
    )


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("preview", "title_tr", "title_ar", "title_en", "created_at")
    search_fields = ("title_ar", "title_tr", "title_en", "alt_text_ar", "alt_text_tr", "alt_text_en")
    readonly_fields = ("created_at", "preview")
    fieldsets = (
        ("Image", {"fields": ("image", "preview")}),
        ("Title", {"fields": ("title_ar", "title_tr", "title_en")}),
        ("Alt text", {"fields": ("alt_text_ar", "alt_text_tr", "alt_text_en")}),
        ("Dates", {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    @admin.display(description="Preview")
    def preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width:72px;height:54px;object-fit:cover;border-radius:6px;">', obj.image.url)
        return "-"
