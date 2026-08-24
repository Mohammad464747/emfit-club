from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import BookingForm
from .models import (
    Booking,
    CleaningLog,
    Coupon,
    Facility,
    Membership,
    MembershipPlan,
    Payment,
    Service,
    Staff,
)
from .services import create_manual_payment


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ClubTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.member = User.objects.create_user(username="member", password="pass", role="member")
        self.staff_user = User.objects.create_user(username="m1", password="pass", role="massage_staff")
        self.staff = Staff.objects.create(user=self.staff_user, display_name="M1", staff_type=Staff.StaffType.MASSAGE)
        self.service = Service.objects.create(
            title_tr="Masaj", title_en="Massage", kind=Service.Kind.MASSAGE, price_tl=1000, is_bookable=True
        )
        self.plan = MembershipPlan.objects.create(name_tr="Aylık", price_tl=100, duration_days=30)

    def test_home_loads(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_membership_request(self):
        response = self.client.post(
            reverse("membership_request"),
            {"plan": self.plan.id, "full_name": "Ali", "phone_number": "123", "email": "a@example.com"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

    def test_booking_success_and_double_booking_block(self):
        day = date.today() + timedelta(days=1)
        data = {
            "service": self.service.id,
            "assigned_staff": self.staff.id,
            "full_name": "Ali",
            "phone_number": "123",
            "email": "a@example.com",
            "booking_date": day,
            "start_time": "11:00",
            "notes": "",
        }
        form = BookingForm(data=data)
        self.assertTrue(form.is_valid(), form.errors)
        booking = form.save()
        self.assertEqual(booking.assigned_staff, self.staff)
        second = BookingForm(data=data)
        self.assertFalse(second.is_valid())

    def test_booking_overlap_block(self):
        day = date.today() + timedelta(days=1)
        Booking.objects.create(
            service=self.service,
            assigned_staff=self.staff,
            full_name="Ali",
            phone_number="123",
            booking_date=day,
            start_time=time(11, 0),
            end_time=time(12, 0),
        )
        form = BookingForm(
            data={
                "service": self.service.id,
                "assigned_staff": self.staff.id,
                "full_name": "Veli",
                "phone_number": "123",
                "booking_date": day,
                "start_time": "11:30",
            }
        )
        self.assertFalse(form.is_valid())

    def test_booking_outside_hours_block(self):
        day = date.today() + timedelta(days=1)
        form = BookingForm(
            data={
                "service": self.service.id,
                "assigned_staff": self.staff.id,
                "full_name": "Ali",
                "phone_number": "123",
                "booking_date": day,
                "start_time": "23:00",
            }
        )
        self.assertFalse(form.is_valid())

    def test_available_staff_endpoint(self):
        response = self.client.get(reverse("available_staff"), {"service": self.service.id})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["staff"][0]["name"], self.staff.display_name)

    def test_available_slots_endpoint(self):
        day = date.today() + timedelta(days=1)
        response = self.client.get(
            reverse("available_slots"), {"service": self.service.id, "staff": self.staff.id, "date": day.isoformat()}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("slots", response.json())

    @override_settings(BOOKING_CANCELLATION_DEADLINE_HOURS=48)
    def test_booking_cancellation_deadline(self):
        day = date.today() + timedelta(days=1)
        booking = Booking.objects.create(
            user=self.member,
            service=self.service,
            assigned_staff=self.staff,
            full_name="Ali",
            phone_number="123",
            booking_date=day,
            start_time=time(11, 0),
            end_time=time(12, 0),
        )
        self.client.login(username="member", password="pass")
        self.client.post(reverse("booking_cancel", args=[booking.pk]))
        booking.refresh_from_db()
        self.assertNotEqual(booking.status, Booking.Status.CANCELLED)

    def test_my_membership_page(self):
        membership = Membership.objects.create(
            user=self.member,
            membership_plan=self.plan,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            status=Membership.Status.ACTIVE,
        )
        self.client.login(username="member", password="pass")
        self.assertContains(self.client.get(reverse("my_membership")), membership.reference_code)

    def test_coupon_and_manual_payment(self):
        coupon = Coupon.objects.create(
            code="SAVE10", discount_percent=10, valid_until=timezone.now() + timedelta(days=1)
        )
        payment = create_manual_payment(user=self.member, amount_tl=100, coupon_code=coupon.code)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        coupon.refresh_from_db()
        self.assertEqual(coupon.used_count, 1)

    def test_last_cleaning(self):
        facility = Facility.objects.create(name_tr="Gym")
        log = CleaningLog.objects.create(facility=facility, cleaned_at="2030-01-01T10:00:00Z")
        self.assertEqual(facility.last_cleaning.id, log.id)

    def test_language_prefix(self):
        self.assertEqual(self.client.get("/en/").status_code, 200)


class AleefMenuOrganizationTests(TestCase):
    def test_organizer_preserves_products_prices_and_expected_order(self):
        from .models import MenuGroup, Product

        call_command("seed_aleef", verbosity=0)
        before = dict(Product.objects.values_list("pk", "base_price"))
        call_command("organize_aleef_menu", verbosity=0)

        self.assertEqual(len(before), 84)
        self.assertEqual(dict(Product.objects.values_list("pk", "base_price")), before)
        self.assertEqual(MenuGroup.objects.get(section__slug="shawarma-plates", slug="shawarma-plates").products.count(), 13)
        self.assertEqual(MenuGroup.objects.get(section__slug="grill-plates", slug="grill-plates").products.count(), 18)
        self.assertFalse(MenuGroup.objects.filter(slug__in={"needs-review", "extras-sauces"}).exists())
        self.assertEqual(MenuGroup.objects.get(section__slug="raw-meat", slug="lamb").products.count(), 6)
        self.assertEqual(MenuGroup.objects.get(section__slug="raw-meat", slug="beef").products.count(), 9)

    def test_product_section_follows_group_when_moved(self):
        from .models import MenuGroup, Product

        call_command("seed_aleef", verbosity=0)
        product = Product.objects.get(internal_name="Tavuk Döner Menü")
        target_group = MenuGroup.objects.get(section__slug="grill-plates", slug="grill-plates")
        product.group = target_group
        product.save()
        product.refresh_from_db()
        self.assertEqual(product.section, target_group.section)
