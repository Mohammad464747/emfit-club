from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.club.models import (
    Branch,
    CleaningLog,
    Drink,
    Equipment,
    Facility,
    FAQItem,
    Membership,
    MembershipPlan,
    Offer,
    PackageFeature,
    Review,
    Service,
    SiteSetting,
    Staff,
    WorkingHour,
)


class Command(BaseCommand):
    help = "Seed Emfit Club demo content if the database is empty."

    def handle(self, *args, **options):
        User = get_user_model()
        SiteSetting.objects.get_or_create(
            pk=1,
            defaults={
                "club_name": "Emfit Club",
                "address_tr": "Sıralı Dükkanlar, Başakşehir, Toros Cd No:3/G, 34480 Başakşehir/İstanbul",
                "address_en": "Sıralı Dükkanlar, Başakşehir, Toros Cd No:3/G, 34480 Başakşehir/Istanbul",
                "phone_number": "+905053891640",
                "whatsapp_number": "+905053891640",
                "contact_email": "hello@emfit.example",
                "google_maps_place_or_query": "Emfit Club Başakşehir İstanbul",
                "hero_title_tr": "Emfit Club",
                "hero_title_en": "Emfit Club",
                "hero_subtitle_tr": "Başakşehir'de spor, sauna ve masaj deneyimi.",
                "hero_subtitle_en": "Gym, sauna and massage in Başakşehir.",
                "footer_text_tr": "Her gün 10:00 - 22:00 arası açığız.",
                "footer_text_en": "Open every day from 10:00 to 22:00.",
            },
        )
        plans = [
            ("Günlük Giriş", "Day Pass", 350, 1),
            ("1 Aylık Üyelik", "1 Month Membership", 3500, 30),
            ("2 Aylık Üyelik", "2 Month Membership", 5500, 60),
            ("3 Aylık Üyelik", "3 Month Membership", 7000, 90),
        ]
        MembershipPlan.objects.exclude(name_tr__in=[plan[0] for plan in plans]).update(is_active=False)
        for order, (tr, en, price, days) in enumerate(plans):
            plan, _ = MembershipPlan.objects.get_or_create(
                name_tr=tr,
                defaults={"name_en": en, "price_tl": price, "duration_days": days, "display_order": order},
            )
            plan.name_en = en
            plan.price_tl = price
            plan.duration_days = days
            plan.is_active = True
            plan.display_order = order
            plan.save()
            features = [
                ("Spor salonu erişimi", "Gym access"),
                ("Sauna dahil", "Sauna included"),
                ("Buhar odası dahil", "Steam room included"),
            ]
            for feature_order, (feature_tr, feature_en) in enumerate(features):
                PackageFeature.objects.get_or_create(
                    plan=plan,
                    title_tr=feature_tr,
                    defaults={"title_en": feature_en, "display_order": feature_order},
                )
        services = [
            (
                "Masaj",
                "Massage",
                Service.Kind.MASSAGE,
                1800,
                True,
                60,
                "Masaj hizmeti 1800 TL. Buhar odası ve sauna masajla ücretsiz kullanılabilir.",
                "Massage is 1800 TL. Steam room and sauna are included with massage.",
            ),
            (
                "Buhar Odası",
                "Steam Room",
                Service.Kind.STEAM_ROOM,
                0,
                False,
                45,
                "Tek başına satılmaz. Masaj, hamam veya spor salonu kullanımıyla ücretsizdir.",
                "Not sold separately. Included with massage, Turkish bath or gym access.",
            ),
            (
                "Kuru Sauna",
                "Dry Sauna",
                Service.Kind.DRY_SAUNA,
                0,
                False,
                45,
                "Tek başına satılmaz. Masaj, hamam veya spor salonu kullanımıyla ücretsizdir.",
                "Not sold separately. Included with massage, Turkish bath or gym access.",
            ),
            (
                "Fitness Alanı",
                "Gym Area",
                Service.Kind.GYM,
                0,
                False,
                60,
                "Günlük giriş ve üyelik planlarıyla kullanılabilir. Buhar ve sauna dahildir.",
                "Available with day pass and memberships. Steam and sauna are included.",
            ),
            (
                "Türk Hamamı",
                "Turkish Bath",
                Service.Kind.TURKISH_BATH,
                0,
                False,
                60,
                "Hamam kullanımıyla buhar ve sauna ücretsizdir. Fiyat için resepsiyonla görüşün.",
                "Steam and sauna are included with Turkish bath. Ask reception for pricing.",
            ),
        ]
        Service.objects.filter(kind="class").update(is_active=False, is_bookable=False)
        for order, (tr, en, kind, price, bookable, duration, description_tr, description_en) in enumerate(services):
            service, _ = Service.objects.get_or_create(
                kind=kind,
                defaults={
                    "title_tr": tr,
                    "title_en": en,
                    "description_tr": description_tr,
                    "description_en": description_en,
                    "price_tl": price,
                    "duration_minutes": duration,
                    "is_bookable": bookable,
                    "display_order": order,
                },
            )
            service.title_tr = tr
            service.title_en = en
            service.description_tr = description_tr
            service.description_en = description_en
            service.price_tl = price
            service.duration_minutes = duration
            service.is_bookable = bookable
            service.is_active = True
            service.display_order = order
            service.save()
        for i in range(1, 6):
            username = f"massage{i}"
            user, _ = User.objects.get_or_create(
                username=username, defaults={"role": "massage_staff", "is_staff": True}
            )
            Staff.objects.get_or_create(
                user=user,
                defaults={
                    "display_name": f"Massage Staff {i}",
                    "staff_type": Staff.StaffType.MASSAGE,
                    "display_order": i,
                },
            )
        for staff_type, name in [
            (Staff.StaffType.SAUNA, "Sauna Specialist"),
            (Staff.StaffType.STEAM, "Steam Room Specialist"),
            (Staff.StaffType.GYM, "Gym Floor Coach"),
        ]:
            Staff.objects.get_or_create(display_name=name, defaults={"staff_type": staff_type, "display_order": 40})
        facilities = ["Gym Area", "Steam Sauna", "Dry Sauna", "Locker Rooms", "Showers", "Massage Rooms"]
        cleaner, _ = User.objects.get_or_create(
            username="reception", defaults={"role": "receptionist", "is_staff": True}
        )
        for order, name in enumerate(facilities):
            facility, _ = Facility.objects.get_or_create(
                name_tr=name, defaults={"name_en": name, "display_order": order}
            )
            if not facility.cleaning_logs.exists():
                CleaningLog.objects.create(facility=facility, cleaned_by=cleaner, cleaned_at=timezone.now())
        drinks = [
            ("Detoks Suyu", "Detox Water", 120),
            ("Protein Shake", "Protein Shake", 220),
            ("Türk Kahvesi", "Turkish Coffee", 90),
        ]
        for order, (tr, en, price) in enumerate(drinks):
            Drink.objects.get_or_create(
                name_tr=tr,
                defaults={
                    "name_en": en,
                    "description_tr": "Taze servis edilir.",
                    "description_en": "Served fresh.",
                    "price_tl": price,
                    "display_order": order,
                },
            )
        faqs = [
            (
                "Sauna için rezervasyon gerekir mi?",
                "Is sauna booking required?",
                "Hayır, sauna açıktır.",
                "No, sauna is open access.",
            ),
            (
                "Masaj rezervasyonu nasıl yapılır?",
                "How can I book massage?",
                "Web formundan saat seçebilirsiniz.",
                "Choose a slot from the booking form.",
            ),
        ]
        for order, (qtr, qen, atr, aen) in enumerate(faqs):
            FAQItem.objects.get_or_create(
                question_tr=qtr,
                defaults={"question_en": qen, "answer_tr": atr, "answer_en": aen, "display_order": order},
            )
        branch, _ = Branch.objects.get_or_create(
            name_tr="Emfit Club Başakşehir",
            defaults={"address_tr": "Başakşehir, İstanbul", "phone_number": "+905053891640", "display_order": 0},
        )
        for weekday in range(7):
            WorkingHour.objects.get_or_create(
                branch=branch, weekday=weekday, defaults={"opens_at": time(10, 0), "closes_at": time(22, 0)}
            )
        Equipment.objects.get_or_create(
            name_tr="Functional Rack",
            defaults={"category": "Strength", "description_tr": "Strength and functional training station."},
        )
        Offer.objects.get_or_create(
            title_tr="Summer Reset",
            defaults={
                "description_tr": "Seasonal discount for new memberships.",
                "discount_percent": 15,
                "starts_at": timezone.now(),
                "ends_at": timezone.now() + timedelta(days=45),
            },
        )
        Review.objects.get_or_create(
            full_name="Demo Member",
            defaults={
                "rating_cleanliness": 5,
                "rating_massage": 5,
                "rating_gym": 4,
                "rating_staff": 5,
                "comment": "Harika deneyim.",
                "is_approved": True,
            },
        )
        member, _ = User.objects.get_or_create(
            username="member", defaults={"role": "member", "email": "member@example.com"}
        )
        plan = MembershipPlan.objects.first()
        if plan and not member.memberships.exists():
            Membership.objects.create(
                user=member,
                membership_plan=plan,
                start_date=date.today(),
                end_date=date.today() + timedelta(days=plan.duration_days),
                status=Membership.Status.ACTIVE,
            )
        self.stdout.write(self.style.SUCCESS("Emfit demo data is ready."))
