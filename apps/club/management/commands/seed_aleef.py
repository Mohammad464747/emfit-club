import os

from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.club.models import ExternalOrderChannel, MenuGroup, MenuSection, Product, SiteSetting, ThemeSetting


SECTIONS = [
    ("shawarma", "Shawarma", "الشاورما", "Shawarma", "Döner tabakları, sandviçler ve hızlı porsiyonlar."),
    ("grills", "Grills", "المشاوي", "Grills", "Kebap, karışık ızgara, mezeler, tatlılar ve içecekler."),
    ("raw-meat", "Raw Meat", "اللحوم النية", "Raw Meat", "Kasap ürünleri, marine tavuk ve ekstralar."),
]

GROUPS = {
    "shawarma": [("plates", "Plates", "الصحون", "Plates"), ("sandwiches-wraps", "Sandwiches & Wraps", "السندويشات والرولات", "Sandwiches & Wraps"), ("quick-portions", "Quick Portions", "حصص سريعة", "Quick Portions")],
    "grills": [("kebab", "Kebab", "كباب", "Kebab"), ("mixed-grill", "Mixed Grill", "مشاوي مشكلة", "Mixed Grill"), ("chicken-grill", "Chicken Grill", "مشاوي دجاج", "Chicken Grill"), ("lamb-grill", "Lamb Grill", "مشاوي غنم", "Lamb Grill"), ("cold-meze", "Cold Meze", "مازة باردة", "Cold Meze"), ("hot-meze", "Hot Meze", "مازة ساخنة", "Hot Meze"), ("drinks", "Drinks", "مشروبات", "Drinks"), ("desserts", "Desserts", "حلويات", "Desserts")],
    "raw-meat": [("chicken-raw", "Chicken Raw", "دجاج ني", "Chicken Raw"), ("marinated-chicken", "Marinated Chicken", "دجاج متبل", "Marinated Chicken"), ("extras", "Extras", "إضافات", "Extras")],
}

PRODUCTS = [
    ("shawarma", "plates", "Tavuk Döner Menü", 300), ("shawarma", "plates", "Double Tavuk Menü", 450), ("shawarma", "plates", "Arabi Tavuk", 200), ("shawarma", "plates", "Double Arabi", 350), ("shawarma", "plates", "Et Döner Menü", 400), ("shawarma", "plates", "Double Et Döner Menü", 650), ("shawarma", "plates", "Arabi Et", 300), ("shawarma", "plates", "Double Et Arabi", 550), ("shawarma", "plates", "Tavuk Döner Tabak (250g)", 500), ("shawarma", "plates", "Et Döner Tabak (250g)", 1100), ("shawarma", "plates", "Karışık Döner Tabak (250g)", 1000),
    ("shawarma", "sandwiches-wraps", "Tavuk Döner", 150), ("shawarma", "sandwiches-wraps", "Double Tavuk Döner", 290), ("shawarma", "sandwiches-wraps", "Et Döner", 280), ("shawarma", "sandwiches-wraps", "Double Et Döner", 430), ("shawarma", "sandwiches-wraps", "Kebab Dürüm", 260), ("shawarma", "sandwiches-wraps", "Adana Dürüm", 260), ("shawarma", "sandwiches-wraps", "Şiş Tavuk", 200), ("shawarma", "sandwiches-wraps", "Kuşbaşı Et Dürüm", 300), ("shawarma", "sandwiches-wraps", "Fahita", 200), ("shawarma", "sandwiches-wraps", "Filadelfiya", 280), ("shawarma", "sandwiches-wraps", "Et Burger / Meat Burger", 300),
    ("shawarma", "quick-portions", "Tavuk Döner (50g)", 100), ("shawarma", "quick-portions", "Et Döner (50g)", 220), ("shawarma", "quick-portions", "Ekmek / خبز", 40),
    ("grills", "kebab", "Fıstıklı Kebab", 600), ("grills", "kebab", "Adana Kebab", 650), ("grills", "kebab", "Lübnan Kebab", 600), ("grills", "kebab", "Şiş Kebab (1 Adet)", 200),
    ("grills", "mixed-grill", "Karışık Izgara (250g)", 650), ("grills", "mixed-grill", "Karışık Izgara (1kg)", 1800),
    ("grills", "chicken-grill", "Şiş Tavuk", 500), ("grills", "chicken-grill", "Tavuk Kanat", 400), ("grills", "chicken-grill", "Şiş Tavuk (1 Adet)", 150), ("grills", "chicken-grill", "Şiş Kanat (1 Adet)", 200),
    ("grills", "lamb-grill", "Kuzu Kebab (0.5kg)", 800), ("grills", "lamb-grill", "Kuzu Kebab (1kg)", 1600), ("grills", "lamb-grill", "Kuzu Lokum", 800), ("grills", "lamb-grill", "Kuzu Karaciğeri", 450), ("grills", "lamb-grill", "Pirzola Koyun (4 adet)", 800), ("grills", "lamb-grill", "Biftek (250g)", 800), ("grills", "lamb-grill", "Yarım Tavuk Kemiksiz / Half Chicken Boneless", 500), ("grills", "lamb-grill", "Şiş Kuşbaşı (1 Adet)", 250),
    ("grills", "cold-meze", "Humus", 150), ("grills", "cold-meze", "Baba Ganuç", 100), ("grills", "cold-meze", "Mohammra", 150), ("grills", "cold-meze", "Fatooş", 150), ("grills", "cold-meze", "Motabal", 150), ("grills", "cold-meze", "Taboula", 150), ("grills", "cold-meze", "Roka zaater", 180), ("grills", "cold-meze", "Sarımsaklı Süzme Yoğurt", 150), ("grills", "cold-meze", "Sarımsak sos", 50),
    ("grills", "hot-meze", "Patates Kızartması / French Fries", 100), ("grills", "hot-meze", "Mercimek çorbası / Lentil Soup", 80), ("grills", "hot-meze", "İçli Köfte / Meat Kebbe (adet)", 50), ("grills", "hot-meze", "İçli Köfte / Meat Kebbe (tabak)", 170),
    ("grills", "drinks", "Cola Turka", 60), ("grills", "drinks", "Kola Sarıyer", 60), ("grills", "drinks", "Ayran", 50), ("grills", "drinks", "Su", 20), ("grills", "drinks", "Küçük Su", 10),
    ("grills", "desserts", "Baklava Dondurmalı", 350), ("grills", "desserts", "Baklava Normal", 300),
    ("raw-meat", "chicken-raw", "Kanat / Wings", 250), ("raw-meat", "chicken-raw", "Tavuk Baget", 75), ("raw-meat", "chicken-raw", "Tavuk Budu", 90), ("raw-meat", "chicken-raw", "Tavuk Göğsü / Chicken Breasts", 175), ("raw-meat", "chicken-raw", "Pirzola Tavuk / Chicken Kastaleta", 150),
    ("raw-meat", "marinated-chicken", "Baharatlı Kanat / Marinated Wings", 350), ("raw-meat", "marinated-chicken", "Baharatlı Tavuk Baget", 110), ("raw-meat", "marinated-chicken", "Baharatlı Tavuk Budu", 140), ("raw-meat", "marinated-chicken", "Baharatlı Tavuk Göğsü / Shish Tavvook", 250),
    ("raw-meat", "extras", "Havuç Turşu", 200), ("raw-meat", "extras", "Biber Turşu", 200), ("raw-meat", "extras", "Karışık Turşu", 200), ("raw-meat", "extras", "Jalabno Turşu", 200), ("raw-meat", "extras", "Kelek Turşu", 200), ("raw-meat", "extras", "Kornison Turşu", 200), ("raw-meat", "extras", "Çengelköy Turşu", 200), ("raw-meat", "extras", "Acı Biber Turşu", 200), ("raw-meat", "extras", "Kiraz Biber Turşu", 200), ("raw-meat", "extras", "Acı Sivri Turşu", 200), ("raw-meat", "extras", "Büyük Acı Biber Turşu", 200), ("raw-meat", "extras", "Zeyinyağı / Olive Oil", 415), ("raw-meat", "extras", "Siyah Zeytin", 200), ("raw-meat", "extras", "Yeşil Zeytin", 200), ("raw-meat", "extras", "Soya sosu", 350), ("raw-meat", "extras", "Nar ekşisi", 180), ("raw-meat", "extras", "Ketchup", 150), ("raw-meat", "extras", "Mayonnaise", 220), ("raw-meat", "extras", "Mustard", 350), ("raw-meat", "extras", "BBQ sos", 150), ("raw-meat", "extras", "Plastik Çatal", 50), ("raw-meat", "extras", "Plastik Kaşık", 60), ("raw-meat", "extras", "Bambu Çöp Şiş Barlar", 90), ("raw-meat", "extras", "Düz Adana Şiş Barlar", 130), ("raw-meat", "extras", "Tabak 18 cm - 25 Adet", 160),
]


class Command(BaseCommand):
    help = "Seed Aleef restaurant menu, settings and a development admin."

    def handle(self, *args, **options):
        settings, _ = SiteSetting.objects.get_or_create(pk=1)
        settings.club_name = "Aleef Döner & Aleef Kasap"
        settings.address_tr = settings.address_tr or "Başakşehir, İstanbul"
        settings.address_ar = settings.address_ar or "باشاك شهير، إسطنبول"
        settings.address_en = settings.address_en or "Başakşehir, Istanbul"
        settings.phone_number = settings.phone_number or "+905053891640"
        settings.whatsapp_number = settings.whatsapp_number or "+905053891640"
        settings.google_maps_place_or_query = settings.google_maps_place_or_query or "Aleef Döner Kasap İstanbul"
        settings.hero_title_tr = "Aleef Döner & Aleef Kasap"
        settings.hero_title_ar = "Aleef Döner & Aleef Kasap"
        settings.hero_title_en = "Aleef Döner & Aleef Kasap"
        settings.hero_subtitle_tr = "Dijital menü"
        settings.hero_subtitle_ar = "قائمة رقمية"
        settings.hero_subtitle_en = "Digital menu"
        settings.footer_text_tr = "Menü ve fiyatlar güncel yönetim panelinden kontrol edilir."
        settings.footer_text_ar = "المنيو والأسعار تُدار من لوحة التحكم."
        settings.footer_text_en = "Menu and prices are managed from the admin panel."
        settings.save()
        ThemeSetting.objects.get_or_create(pk=1)

        sections = {}
        for order, (slug, tr, ar, en, desc_tr) in enumerate(SECTIONS):
            section, _ = MenuSection.objects.update_or_create(
                slug=slug,
                defaults={
                    "title_tr": tr,
                    "title_ar": ar,
                    "title_en": en,
                    "description_tr": desc_tr,
                    "description_ar": ar,
                    "description_en": desc_tr,
                    "display_order": order,
                    "is_default": True,
                    "is_visible": True,
                    "show_on_homepage": True,
                    "show_on_menu_page": True,
                    "show_on_shawarma_page": slug == "shawarma",
                    "show_on_grills_page": slug == "grills",
                    "show_on_raw_meat_page": slug == "raw-meat",
                },
            )
            sections[slug] = section

        groups = {}
        for section_slug, items in GROUPS.items():
            for order, (slug, tr, ar, en) in enumerate(items):
                group, _ = MenuGroup.objects.update_or_create(
                    section=sections[section_slug],
                    slug=slug,
                    defaults={"title_tr": tr, "title_ar": ar, "title_en": en, "display_order": order, "is_visible": True},
                )
                groups[(section_slug, slug)] = group

        for order, (section_slug, group_slug, name, price) in enumerate(PRODUCTS):
            group = groups[(section_slug, group_slug)]
            product_slug = slugify(name, allow_unicode=True)[:50] or f"item-{order}"
            existing = Product.objects.filter(internal_name=name)
            if name == "Şiş Tavuk":
                existing = existing.filter(base_price=price)
            if not existing.exists():
                Product.objects.create(
                    group=group,
                    slug=product_slug,
                    section=sections[section_slug],
                    internal_name=name,
                    name_tr=name,
                    name_ar=name,
                    name_en=name,
                    base_price=price,
                    currency="TRY",
                    unit_label_tr="TRY",
                    unit_label_ar="ليرة تركية",
                    unit_label_en="TRY",
                    is_visible=True,
                    is_available=True,
                    is_featured=order in {0, 4, 11, 25, 29, 38, 55, 62},
                    sort_order=order,
                    notes_internal="Seeded from visual POS screenshot reading; verify spelling and translation.",
                )

        channels = [
            ("whatsapp", "WhatsApp", "واتساب", "WhatsApp", f"https://wa.me/{settings.whatsapp_number.replace('+', '')}"),
            ("trendyol", "Trendyol Yemek", "ترينديول", "Trendyol Yemek", settings.trendyol_url),
            ("migros", "Migros Yemek", "ميغروس", "Migros Yemek", settings.migros_yemek_url),
            ("yemeksepeti", "Yemeksepeti", "يمك سبتي", "Yemeksepeti", settings.yemeksepeti_url),
        ]
        for order, (channel, tr, ar, en, url) in enumerate(channels):
            ExternalOrderChannel.objects.update_or_create(
                channel=channel,
                defaults={"label_tr": tr, "label_ar": ar, "label_en": en, "url": url, "display_order": order},
            )

        User = get_user_model()
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@aleef.local", "is_staff": True, "is_superuser": True},
        )
        admin.email = admin.email or "admin@aleef.local"
        admin.is_staff = True
        admin.is_superuser = True
        seed_password = os.environ.get("ALEEF_SEED_ADMIN_PASSWORD")
        if seed_password or created or django_settings.DEBUG:
            admin.set_password(seed_password or "admin12345")
        admin.save()
        call_command("organize_aleef_menu")
        self.stdout.write(self.style.SUCCESS("Aleef menu seed is ready. Dev admin: admin / admin12345"))
