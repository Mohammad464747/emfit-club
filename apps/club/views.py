from datetime import datetime
from io import BytesIO

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.sitemaps import Sitemap
from django.contrib.sitemaps.views import sitemap
from django.core.cache import cache
from django.db.models import Prefetch, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import (
    BookingForm,
    ComplaintForm,
    ContactMessageForm,
    MembershipRequestForm,
    ReviewForm,
    UserProfileForm,
    WaitlistEntryForm,
)
from .models import (
    BeforeAfterImage,
    BlogPost,
    Booking,
    Branch,
    ClassSession,
    Complaint,
    ContactMessage,
    Drink,
    Equipment,
    Facility,
    FAQItem,
    GalleryImage,
    MembershipPlan,
    MembershipRequest,
    ExternalOrderChannel,
    MenuSection,
    Offer,
    Payment,
    Product,
    Review,
    Service,
    Staff,
    Trainer,
    UserProfile,
    WaitlistEntry,
)
from .services import (
    available_slots_for,
    can_cancel_booking,
    create_notification,
    staff_queryset_for_service,
)


SECTION_PAGE_FLAGS = {
    "shawarma": "show_on_shawarma_page",
    "grills": "show_on_grills_page",
    "raw-meat": "show_on_raw_meat_page",
}


def menu_qr_code(request):
    import qrcode

    menu_url = request.build_absolute_uri(reverse("menu_landing"))
    qr = qrcode.QRCode(version=None, box_size=10, border=4)
    qr.add_data(menu_url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#111111", back_color="#ffffff")
    output = BytesIO()
    image.save(output, format="PNG")
    response = HttpResponse(output.getvalue(), content_type="image/png")
    response["Cache-Control"] = "no-store"
    return response


class HomeView(TemplateView):
    template_name = "club/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "sections": MenuSection.objects.filter(is_visible=True, show_on_homepage=True).order_by(
                    "display_order"
                ),
                "gallery_images": GalleryImage.objects.filter(is_featured=True)[:6],
                "order_channels": ExternalOrderChannel.objects.filter(is_enabled=True).exclude(url=""),
            }
        )
        return context


class MenuLandingView(ListView):
    model = MenuSection
    template_name = "club/menu_landing.html"
    context_object_name = "sections"

    def get_queryset(self):
        return MenuSection.objects.filter(is_visible=True, show_on_menu_page=True).prefetch_related("groups")


class MenuSectionView(DetailView):
    model = MenuSection
    template_name = "club/menu_section.html"
    context_object_name = "section"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return MenuSection.objects.filter(is_visible=True).prefetch_related("groups")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        products = Product.objects.filter(
            section=self.object, group__is_visible=True, is_visible=True
        ).select_related("group", "image")
        query = self.request.GET.get("q", "").strip()
        group = self.request.GET.get("group", "").strip()
        available = self.request.GET.get("available") == "1"
        featured = self.request.GET.get("featured") == "1"
        spicy = self.request.GET.get("spicy") == "1"
        if query:
            products = products.filter(
                Q(internal_name__icontains=query)
                | Q(name_tr__icontains=query)
                | Q(name_ar__icontains=query)
                | Q(name_en__icontains=query)
            )
        if group:
            products = products.filter(group__slug=group)
        if available:
            products = products.filter(is_available=True)
        if featured:
            products = products.filter(is_featured=True)
        if spicy:
            products = products.filter(is_spicy=True)
        context["products"] = products
        context["groups"] = self.object.groups.filter(is_visible=True)
        page_flag = SECTION_PAGE_FLAGS.get(self.object.slug)
        visible_groups = Prefetch(
            "groups",
            queryset=self.object.groups.model.objects.filter(is_visible=True).prefetch_related(
                Prefetch(
                    "products",
                    queryset=Product.objects.filter(is_visible=True, group__is_visible=True).select_related("image"),
                    to_attr="visible_products",
                )
            ),
            to_attr="visible_groups",
        )
        context["additional_sections"] = (
            MenuSection.objects.filter(is_visible=True, **{page_flag: True})
            .exclude(pk=self.object.pk)
            .prefetch_related(visible_groups)
            if page_flag
            else MenuSection.objects.none()
        )
        context["query"] = query
        context["selected_group"] = group
        return context


class RegisterView(CreateView):
    form_class = UserCreationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("my_profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, _("Your account has been created."))
        return response


class PageContextMixin:
    page_title = ""
    template_name = "club/page.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.page_title
        return context


class PublicFormThrottleMixin:
    throttle_limit = 8
    throttle_window = 15 * 60

    def form_valid(self, form):
        ip = self.request.META.get("REMOTE_ADDR", "unknown")
        key = f"form-throttle:{self.__class__.__name__}:{ip}"
        count = cache.get(key, 0)
        if count >= self.throttle_limit:
            form.add_error(None, _("Too many submissions. Please try again later."))
            return self.form_invalid(form)
        cache.set(key, count + 1, self.throttle_window)
        return super().form_valid(form)


class AboutView(PageContextMixin, TemplateView):
    page_title = _("About Emfit Club")


class ServicesView(ListView):
    model = Service
    template_name = "club/services.html"
    context_object_name = "services"

    def get_queryset(self):
        return Service.objects.filter(is_active=True).exclude(kind="class")


class ServiceDetailView(DetailView):
    model = Service
    template_name = "club/service_detail.html"
    slug_field = "kind"
    slug_url_kwarg = "kind"


class MembershipPlansView(ListView):
    model = MembershipPlan
    template_name = "club/membership_plans.html"
    context_object_name = "plans"

    def get_queryset(self):
        return MembershipPlan.objects.filter(is_active=True).prefetch_related("features")


class GalleryView(ListView):
    model = GalleryImage
    template_name = "club/gallery.html"
    context_object_name = "images"
    paginate_by = 12

    def get_queryset(self):
        qs = GalleryImage.objects.all()
        category = self.request.GET.get("category")
        if category:
            qs = qs.filter(category=category)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = GalleryImage.objects.exclude(category="").values_list("category", flat=True).distinct()
        context["selected_category"] = self.request.GET.get("category", "")
        return context


class StaffView(ListView):
    model = Staff
    template_name = "club/staff.html"
    context_object_name = "staff_members"

    def get_queryset(self):
        return Staff.objects.filter(is_active=True).select_related("trainer_profile")


class DrinksView(ListView):
    model = Drink
    template_name = "club/drinks.html"
    context_object_name = "drinks"

    def get_queryset(self):
        return Drink.objects.filter(is_available=True)


class FAQView(ListView):
    model = FAQItem
    template_name = "club/faq.html"
    context_object_name = "faqs"

    def get_queryset(self):
        return FAQItem.objects.filter(is_active=True)


class ContactView(PublicFormThrottleMixin, CreateView):
    model = ContactMessage
    form_class = ContactMessageForm
    template_name = "club/contact.html"
    success_url = reverse_lazy("contact")

    def form_valid(self, form):
        response = super().form_valid(form)
        create_notification(
            "contact_message",
            form.instance.email,
            _("Contact message received"),
            _("We will reply as soon as possible."),
            related=form.instance,
        )
        messages.success(self.request, _("Your message has been sent."))
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["branches"] = Branch.objects.filter(is_active=True).prefetch_related("working_hours")
        return context


class ReviewsView(ListView):
    model = Review
    template_name = "club/reviews.html"
    context_object_name = "reviews"
    paginate_by = 9

    def get_queryset(self):
        return Review.objects.filter(is_approved=True).order_by("-created_at")


class BlogListView(ListView):
    model = BlogPost
    template_name = "club/blog.html"
    context_object_name = "posts"
    paginate_by = 9

    def get_queryset(self):
        return BlogPost.objects.filter(is_published=True)


class BlogDetailView(DetailView):
    model = BlogPost
    template_name = "club/blog_detail.html"
    slug_field = "slug"
    slug_url_kwarg = "slug"


class OffersView(ListView):
    model = Offer
    template_name = "club/offers.html"
    context_object_name = "offers"

    def get_queryset(self):
        return Offer.objects.filter(is_active=True, starts_at__lte=timezone.now(), ends_at__gte=timezone.now())


class ClassScheduleView(ListView):
    model = ClassSession
    template_name = "club/class_schedule.html"
    context_object_name = "classes"

    def get_queryset(self):
        return ClassSession.objects.filter(is_active=True, starts_at__gte=timezone.now()).select_related(
            "trainer__staff", "service"
        )


class MyProfileView(LoginRequiredMixin, UpdateView):
    model = UserProfile
    form_class = UserProfileForm
    template_name = "club/my_profile.html"
    success_url = reverse_lazy("my_profile")

    def get_object(self, queryset=None):
        obj, _ = UserProfile.objects.get_or_create(user=self.request.user)
        return obj

    def form_valid(self, form):
        messages.success(self.request, _("Your profile has been updated."))
        return super().form_valid(form)


class MyBookingsView(LoginRequiredMixin, ListView):
    model = Booking
    template_name = "club/my_bookings.html"
    context_object_name = "bookings"
    paginate_by = 20

    def get_queryset(self):
        return (
            Booking.objects.filter(user=self.request.user)
            .select_related("service", "assigned_staff")
            .order_by("-booking_date", "-start_time")
        )


class MyPaymentsView(LoginRequiredMixin, ListView):
    model = Payment
    template_name = "club/my_payments.html"
    context_object_name = "payments"
    paginate_by = 20

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).select_related("membership", "booking", "coupon")


class StaticPolicyView(PageContextMixin, TemplateView):
    pass


class TransformationStoriesView(ListView):
    model = BeforeAfterImage
    template_name = "club/transformations.html"
    context_object_name = "stories"


class EquipmentView(ListView):
    model = Equipment
    template_name = "club/equipment.html"
    context_object_name = "equipment"

    def get_queryset(self):
        return Equipment.objects.filter(is_active=True)


class MembershipRequestView(PublicFormThrottleMixin, CreateView):
    model = MembershipRequest
    form_class = MembershipRequestForm
    template_name = "club/form.html"
    success_url = reverse_lazy("home")
    extra_context = {"title": _("Request membership")}

    def form_valid(self, form):
        response = super().form_valid(form)
        create_notification(
            "membership_request",
            form.instance.email,
            _("Membership request received"),
            _("We will contact you soon."),
            related=form.instance,
        )
        messages.success(self.request, _("Your membership request has been received."))
        return response


class MyMembershipView(LoginRequiredMixin, TemplateView):
    template_name = "club/my_membership.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["membership"] = self.request.user.memberships.order_by("-end_date").first()
        return context


class BookingCreateView(PublicFormThrottleMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = "club/form.html"
    success_url = reverse_lazy("booking_success")
    extra_context = {"title": _("Book a service")}

    def form_valid(self, form):
        form.instance.user = self.request.user if self.request.user.is_authenticated else None
        response = super().form_valid(form)
        create_notification(
            "booking_created",
            form.instance.email,
            _("Booking received"),
            _("Your booking request was received."),
            user=form.instance.user,
            related=form.instance,
        )
        messages.success(self.request, _("Your booking has been created."))
        return response


class BookingUpdateView(LoginRequiredMixin, UpdateView):
    model = Booking
    form_class = BookingForm
    template_name = "club/form.html"
    success_url = reverse_lazy("my_bookings")
    extra_context = {"title": _("Edit booking")}

    def get_queryset(self):
        return Booking.objects.filter(
            user=self.request.user, status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]
        )


class BookingCancelView(LoginRequiredMixin, View):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, user=request.user)
        if not can_cancel_booking(booking):
            messages.error(request, _("This booking can no longer be cancelled online."))
            return redirect("my_bookings")
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status", "updated_at"])
        messages.success(request, _("Booking cancelled."))
        return redirect("my_bookings")


class WaitlistCreateView(PublicFormThrottleMixin, CreateView):
    model = WaitlistEntry
    form_class = WaitlistEntryForm
    template_name = "club/form.html"
    success_url = reverse_lazy("my_bookings")
    extra_context = {"title": _("Join waitlist")}

    def form_valid(self, form):
        form.instance.user = self.request.user if self.request.user.is_authenticated else None
        messages.success(self.request, _("You have joined the waitlist."))
        return super().form_valid(form)


class AvailableStaffView(View):
    def get(self, request):
        service = get_object_or_404(Service, pk=request.GET.get("service"), is_active=True, is_bookable=True)
        staff = staff_queryset_for_service(service)
        return JsonResponse({"staff": [{"id": item.id, "name": item.display_name} for item in staff]})


class AvailableSlotsView(View):
    def get(self, request):
        service = get_object_or_404(Service, pk=request.GET.get("service"), is_active=True, is_bookable=True)
        staff = get_object_or_404(Staff, pk=request.GET.get("staff"), is_active=True)
        booking_date = datetime.strptime(request.GET.get("date"), "%Y-%m-%d").date()
        if not staff_queryset_for_service(service).filter(pk=staff.pk).exists():
            return JsonResponse({"slots": []})
        return JsonResponse({"slots": available_slots_for(service, staff, booking_date)})


class BookingSuccessView(TemplateView):
    template_name = "club/booking_success.html"


class ReviewCreateView(PublicFormThrottleMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = "club/form.html"
    success_url = reverse_lazy("home")
    extra_context = {"title": _("Leave a review")}

    def form_valid(self, form):
        form.instance.user = self.request.user if self.request.user.is_authenticated else None
        messages.success(self.request, _("Thank you. Your review will appear after approval."))
        return super().form_valid(form)


class ComplaintCreateView(PublicFormThrottleMixin, CreateView):
    model = Complaint
    form_class = ComplaintForm
    template_name = "club/form.html"
    success_url = reverse_lazy("home")
    extra_context = {"title": _("Send a complaint")}

    def form_valid(self, form):
        response = super().form_valid(form)
        create_notification(
            "complaint_created",
            form.instance.email,
            _("Complaint received"),
            _("Your message has been saved."),
            related=form.instance,
        )
        messages.success(self.request, _("Your complaint has been received."))
        return response


class RobotsView(View):
    def get(self, request):
        sitemap_url = request.build_absolute_uri(reverse("root_sitemap"))
        return HttpResponse(f"User-agent: *\nAllow: /\nSitemap: {sitemap_url}\n", content_type="text/plain")


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return [
            "home",
            "about",
            "services",
            "membership_plans",
            "staff",
            "drinks",
            "faq",
            "contact",
            "reviews",
            "offers",
            "booking_create",
            "membership_request",
            "terms",
            "privacy",
        ]

    def location(self, item):
        return reverse(item)


class ServiceSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Service.objects.filter(is_active=True)

    def location(self, item):
        return reverse("service_detail", args=[item.kind])


class EmfitSitemapView(View):
    def get(self, request):
        return sitemap(request, {"static": StaticSitemap(), "services": ServiceSitemap()})
