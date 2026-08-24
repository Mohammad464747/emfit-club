from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.club.models import MenuGroup, MenuSection, Product


SECTION_DEFINITIONS = [
    ("shawarma-plates", "Döner Tabakları", "أطباق الشاورما", "Shawarma Plates", "shawarma"),
    ("grill-plates", "Izgara Tabakları", "أطباق المشاوي", "Grill Plates", "grills"),
    ("sandwiches-wraps", "Sandviçler ve Dürümler", "السندويشات", "Sandwiches & Wraps", "shawarma"),
    ("hot-cold-meze", "Sıcak ve Soğuk Mezeler", "المازة الساخنة والباردة", "Hot & Cold Meze", "grills"),
    ("drinks", "İçecekler", "المشروبات", "Drinks", "grills"),
    ("raw-meat", "Çiğ Et / Kasap", "اللحوم النية", "Raw Meat", "raw_meat"),
]

GROUP_DEFINITIONS = {
    "shawarma-plates": [
        ("shawarma-plates", "Döner Tabakları", "أطباق الشاورما", "Shawarma Plates", True),
    ],
    "grill-plates": [
        ("grill-plates", "Izgara Tabakları", "أطباق المشاوي", "Grill Plates", True),
    ],
    "sandwiches-wraps": [
        ("sandwiches-wraps", "Sandviçler ve Dürümler", "السندويشات", "Sandwiches & Wraps", True),
    ],
    "hot-cold-meze": [
        ("cold-meze", "Soğuk Mezeler", "المازة الباردة", "Cold Meze", True),
        ("hot-meze", "Sıcak Mezeler", "المازة الساخنة", "Hot Meze", True),
    ],
    "drinks": [
        ("drinks", "İçecekler", "المشروبات", "Drinks", True),
    ],
    "raw-meat": [
        ("lamb", "Kuzu Eti", "لحم غنم", "Lamb", True),
        ("beef", "Dana Eti", "لحم عجل", "Beef", True),
        ("chicken", "Tavuk", "دجاج", "Chicken", True),
    ],
}

SHAWARMA_PLATES = [
    "Tavuk Döner Menü", "Double Tavuk Menü", "Arabi Tavuk", "Double Arabi", "Et Döner Menü",
    "Double Et Döner Menü", "Arabi Et", "Double Et Arabi", "Tavuk Döner Tabak (250g)",
    "Et Döner Tabak (250g)", "Karışık Döner Tabak (250g)", "Tavuk Döner (50g)", "Et Döner (50g)",
]
GRILL_PLATES = [
    "Fıstıklı Kebab", "Adana Kebab", "Lübnan Kebab", "Şiş Kebab (1 Adet)", "Karışık Izgara (250g)",
    "Karışık Izgara (1kg)", ("Şiş Tavuk", 500), "Tavuk Kanat", "Şiş Tavuk (1 Adet)",
    "Şiş Kanat (1 Adet)", "Kuzu Kebab (0.5kg)", "Kuzu Kebab (1kg)", "Kuzu Lokum",
    "Kuzu Karaciğeri", "Pirzola Koyun (4 adet)", "Biftek (250g)",
    "Yarım Tavuk Kemiksiz / Half Chicken Boneless", "Şiş Kuşbaşı (1 Adet)",
]
SANDWICHES = [
    "Tavuk Döner", "Double Tavuk Döner", "Et Döner", "Double Et Döner", "Kebab Dürüm", "Adana Dürüm",
    ("Şiş Tavuk", 200), "Kuşbaşı Et Dürüm", "Fahita", "Filadelfiya", "Et Burger / Meat Burger",
]
COLD_MEZE = [
    "Humus", "Baba Ganuç", "Mohammra", "Fatooş", "Motabal", "Taboula", "Roka zaater",
    "Sarımsaklı Süzme Yoğurt", "Sarımsak sos",
]
HOT_MEZE = [
    "Patates Kızartması / French Fries", "Mercimek çorbası / Lentil Soup",
    "İçli Köfte / Meat Kebbe (adet)", "İçli Köfte / Meat Kebbe (tabak)",
]
DRINKS = ["Cola Turka", "Kola Sarıyer", "Ayran", "Su", "Küçük Su"]
RAW_CHICKEN = [
    "Kanat / Wings", "Tavuk Baget", "Tavuk Budu", "Tavuk Göğsü / Chicken Breasts",
    "Pirzola Tavuk / Chicken Kastaleta", "Baharatlı Kanat / Marinated Wings", "Baharatlı Tavuk Baget",
    "Baharatlı Tavuk Budu", "Baharatlı Tavuk Göğsü / Shish Tavvook",
]
RAW_CHICKEN_DETAILS = {
    "Kanat / Wings": ("Kanat", "أجنحة دجاج"),
    "Baharatlı Kanat / Marinated Wings": ("Baharatlı Kanat", "أجنحة دجاج متبلة"),
    "Tavuk Baget": ("Tavuk Baget", "دبوس دجاج"),
    "Baharatlı Tavuk Baget": ("Baharatlı Tavuk Baget", "دبوس دجاج متبل"),
    "Tavuk Budu": ("Tavuk Budu", "أفخاذ دجاج"),
    "Baharatlı Tavuk Budu": ("Baharatlı Tavuk Budu", "أفخاذ دجاج متبلة"),
    "Tavuk Göğsü / Chicken Breasts": ("Tavuk Göğsü", "صدر دجاج"),
    "Baharatlı Tavuk Göğsü / Shish Tavvook": ("Baharatlı Tavuk Göğsü", "صدر دجاج متبل"),
    "Pirzola Tavuk / Chicken Kastaleta": ("Pirzola Tavuk", "شرحات دجاج"),
}
LAMB_DETAILS = [
    ("Baharatlı Kebab", "كباب غنم متبل", 1000),
    ("Kebab", "كباب غنم", 900),
    ("Kuzu Kuşbaşı", "لحم غنم مكعبات", 1150),
    ("Yağlı Kıyma", "لحمة مفرومة دسمة", 1000),
    ("Yağsız Kıyma", "لحمة مفرومة خالية من الدهن", 1200),
    ("Kuyruk Yağı", "لية", 400),
]
BEEF_DETAILS = [
    ("Baharatlı Kebab", "كباب بقر متبل", 1000),
    ("Kebab", "كباب بقر", 900),
    ("Yağsız Kıyma", "لحمة مفرومة خالية من الدهن", 1100),
    ("Kıyma", "لحمة مفرومة", 1100),
    ("Kuşbaşı", "لحم بقر مكعبات", 1100),
    ("Bonfile", "بونفليه", 800),
    ("Bonfile Parçaları", "قطع بونفليه", 1800),
    ("Prizola / Kastaleta", "كستليتا بقر", 1200),
    ("Izgaralık Kuşbaşı", "مكعبات للشوي", 1800),
]
DELETED_PRODUCT_NAMES = [
    "Ekmek / خبز",
    "Baklava Dondurmalı",
    "Baklava Normal",
    "Havuç Turşu", "Biber Turşu", "Karışık Turşu", "Jalabno Turşu", "Kelek Turşu", "Kornison Turşu",
    "Çengelköy Turşu", "Acı Biber Turşu", "Kiraz Biber Turşu", "Acı Sivri Turşu",
    "Büyük Acı Biber Turşu", "Zeyinyağı / Olive Oil", "Siyah Zeytin", "Yeşil Zeytin", "Soya sosu",
    "Nar ekşisi", "Ketchup", "Mayonnaise", "Mustard", "BBQ sos", "Plastik Çatal", "Plastik Kaşık",
    "Bambu Çöp Şiş Barlar", "Düz Adana Şiş Barlar", "Tabak 18 cm - 25 Adet",
]

ASSIGNMENTS = [
    ("shawarma-plates", "shawarma-plates", SHAWARMA_PLATES),
    ("grill-plates", "grill-plates", GRILL_PLATES),
    ("sandwiches-wraps", "sandwiches-wraps", SANDWICHES),
    ("hot-cold-meze", "cold-meze", COLD_MEZE),
    ("hot-cold-meze", "hot-meze", HOT_MEZE),
    ("drinks", "drinks", DRINKS),
    ("raw-meat", "chicken", RAW_CHICKEN),
]

DELETED_GROUP_SLUGS = {
    "chicken-raw",
    "marinated-chicken",
    "extras",
    "shawarma-add-ons",
    "grill-sandwiches",
    "lamb-by-kg",
    "beef-by-kg",
    "minced-kebab-meat",
    "pickles-sauces",
    "packaging-grill-tools",
    "needs-review",
    "extras-sauces",
}


def product_query(item):
    if isinstance(item, tuple):
        return Product.objects.filter(internal_name=item[0], base_price=item[1])
    return Product.objects.filter(internal_name=item)


class Command(BaseCommand):
    help = "Organize Aleef into six public menu sections without changing products, names, or prices."

    @transaction.atomic
    def handle(self, *args, **options):
        deleted_products, _ = Product.objects.filter(internal_name__in=DELETED_PRODUCT_NAMES).delete()

        before_count = Product.objects.count()
        before_names = dict(Product.objects.values_list("pk", "internal_name"))
        before_prices = dict(Product.objects.values_list("pk", "base_price"))
        created_count = 0

        sections = {}
        groups = {}
        desired_section_slugs = {definition[0] for definition in SECTION_DEFINITIONS}
        for order, (slug, tr, ar, en, placement) in enumerate(SECTION_DEFINITIONS):
            section, _ = MenuSection.objects.update_or_create(
                slug=slug,
                defaults={
                    "title_tr": tr, "title_ar": ar, "title_en": en, "display_order": order,
                    "is_default": True, "is_visible": True,
                    "show_on_homepage": True,
                    "show_on_menu_page": True,
                    "show_on_shawarma_page": placement == "shawarma",
                    "show_on_grills_page": placement == "grills",
                    "show_on_raw_meat_page": placement == "raw_meat",
                },
            )
            sections[slug] = section
        MenuSection.objects.exclude(slug__in=desired_section_slugs).update(is_visible=False)

        for section_slug, definitions in GROUP_DEFINITIONS.items():
            section = sections[section_slug]
            desired_group_slugs = set()
            for order, (slug, tr, ar, en, visible) in enumerate(definitions):
                desired_group_slugs.add(slug)
                group, _ = MenuGroup.objects.update_or_create(
                    section=section,
                    slug=slug,
                    defaults={
                        "title_tr": tr, "title_ar": ar, "title_en": en,
                        "display_order": order, "is_visible": visible,
                    },
                )
                groups[(section_slug, slug)] = group
            MenuGroup.objects.filter(section=section).exclude(slug__in=desired_group_slugs).update(is_visible=False)

        raw_meat_ids = set()
        for group_slug, details in (("lamb", LAMB_DETAILS), ("beef", BEEF_DETAILS)):
            target_group = groups[("raw-meat", group_slug)]
            for order, (name, name_ar, price) in enumerate(details):
                product = Product.objects.filter(group=target_group, internal_name=name).first()
                if product is None:
                    product = Product.objects.create(
                        section=target_group.section,
                        group=target_group,
                        internal_name=name,
                        slug=slugify(name, allow_unicode=True),
                        name_tr=name,
                        name_ar=name_ar,
                        name_en=name,
                        base_price=price,
                        currency="TRY",
                        unit_type=Product.UnitType.KILOGRAM,
                        unit_label_tr="kg",
                        unit_label_ar="كغ",
                        unit_label_en="kg",
                        sort_order=order,
                        is_available=True,
                        is_visible=True,
                    )
                    created_count += 1
                else:
                    product.name_ar = name_ar
                    product.unit_type = Product.UnitType.KILOGRAM
                    product.unit_label_tr = "kg"
                    product.unit_label_ar = "كغ"
                    product.unit_label_en = "kg"
                    product.sort_order = order
                    product.save(update_fields=[
                        "name_ar", "unit_type", "unit_label_tr", "unit_label_ar", "unit_label_en",
                        "sort_order", "updated_at",
                    ])
                raw_meat_ids.add(product.pk)

        assigned_ids = set(raw_meat_ids)
        for section_slug, group_slug, items in ASSIGNMENTS:
            group = groups[(section_slug, group_slug)]
            order = 0
            for item in items:
                for product in product_query(item).order_by("pk"):
                    if product.pk in assigned_ids:
                        continue
                    product.group = group
                    product.sort_order = order
                    product.save(update_fields=["section", "group", "sort_order", "updated_at"])
                    assigned_ids.add(product.pk)
                    order += 1

        for internal_name, (name_tr, name_ar) in RAW_CHICKEN_DETAILS.items():
            Product.objects.filter(internal_name=internal_name).update(
                name_tr=name_tr,
                name_ar=name_ar,
                unit_type=Product.UnitType.KILOGRAM,
                unit_label_tr="kg",
                unit_label_ar="كغ",
                unit_label_en="kg",
            )

        leftovers = Product.objects.exclude(pk__in=assigned_ids).order_by("pk")
        if leftovers.exists():
            leftovers.update(is_visible=False)

        after_names = dict(Product.objects.values_list("pk", "internal_name"))
        after_prices = dict(Product.objects.values_list("pk", "base_price"))
        existing_names_unchanged = all(after_names.get(pk) == value for pk, value in before_names.items())
        existing_prices_unchanged = all(after_prices.get(pk) == value for pk, value in before_prices.items())
        if Product.objects.count() != before_count + created_count or not existing_names_unchanged or not existing_prices_unchanged:
            raise RuntimeError("Safety check failed: product count, names, or prices changed.")

        deleted_groups, _ = MenuGroup.objects.filter(slug__in=DELETED_GROUP_SLUGS, products__isnull=True).delete()

        self.stdout.write(self.style.SUCCESS(
            f"Organized {Product.objects.count()} products into six sections; "
            f"deleted {deleted_products} unwanted products and {deleted_groups} unwanted groups; "
            f"added {created_count}, existing prices unchanged."
        ))
