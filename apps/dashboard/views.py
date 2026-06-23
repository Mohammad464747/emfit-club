import csv

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, TemplateView

from apps.club.models import (
    Booking,
    CleaningLog,
    Complaint,
    ContactMessage,
    Membership,
    MembershipPlan,
    MembershipRequest,
    Offer,
    Payment,
    Review,
    Service,
)
from apps.club.services import dashboard_metrics, mark_payment_paid


class InternalAccessMixin(LoginRequiredMixin, UserPassesTestMixin):
    allowed_roles = {"super_admin", "manager", "receptionist"}

    def test_func(self):
        user = self.request.user
        return user.is_superuser or user.role in self.allowed_roles

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return HttpResponseForbidden("Forbidden")
        return super().handle_no_permission()


class DashboardView(InternalAccessMixin, TemplateView):
    template_name = "dashboard/index.html"

    def get_context_data(self, **kwargs):
        metrics = dashboard_metrics()
        context = super().get_context_data(**kwargs)
        context.update(metrics)
        context.update(
            {
                "new_membership_requests": MembershipRequest.objects.filter(
                    status=MembershipRequest.Status.NEW
                ).count(),
                "complaint_count": Complaint.objects.count(),
                "top_plan": MembershipPlan.objects.annotate(total=Count("membershiprequest"))
                .order_by("-total")
                .first(),
                "top_service": Service.objects.annotate(total=Count("booking")).order_by("-total").first(),
                "latest_cleaning": CleaningLog.objects.select_related("facility", "cleaned_by")[:8],
                "recent_reviews": Review.objects.order_by("-created_at")[:5],
                "status_labels": [row["status"] for row in metrics["status_counts"]],
                "status_values": [row["total"] for row in metrics["status_counts"]],
            }
        )
        return context


class DashboardListView(InternalAccessMixin, ListView):
    template_name = "dashboard/list.html"
    context_object_name = "objects"
    title = ""
    model = Booking
    search_fields = []
    filter_fields = []

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.title
        context["fields"] = self.fields
        context["rows"] = [(obj, [getattr(obj, field) for field in self.fields]) for obj in context["objects"]]
        context["search"] = self.request.GET.get("q", "")
        return context

    def apply_common_filters(self, qs):
        q = self.request.GET.get("q")
        if q and self.search_fields:
            from django.db.models import Q

            query = Q()
            for field in self.search_fields:
                query |= Q(**{f"{field}__icontains": q})
            qs = qs.filter(query)
        for field in self.filter_fields:
            value = self.request.GET.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs


class BookingManageView(DashboardListView):
    allowed_roles = {"super_admin", "manager", "receptionist", "massage_staff", "trainer"}
    title = "Bookings"
    model = Booking
    fields = ["full_name", "service", "assigned_staff", "booking_date", "start_time", "status"]
    search_fields = ["full_name", "phone_number", "email", "service__title_tr", "service__title_en"]
    filter_fields = ["status", "booking_date", "service", "assigned_staff"]

    def get_queryset(self):
        qs = Booking.objects.select_related("service", "assigned_staff").order_by("-booking_date", "-start_time")
        user = self.request.user
        if not (user.is_superuser or user.role in {"super_admin", "manager", "receptionist"}):
            qs = qs.filter(assigned_staff__user=user)
        return self.apply_common_filters(qs)


class MembershipManageView(DashboardListView):
    title = "Memberships"
    model = Membership
    fields = ["reference_code", "user", "membership_plan", "status", "start_date", "end_date"]
    search_fields = ["reference_code", "user__username", "user__email"]
    filter_fields = ["status"]

    def get_queryset(self):
        return self.apply_common_filters(
            Membership.objects.select_related("user", "membership_plan").order_by("-end_date")
        )


class ComplaintManageView(DashboardListView):
    title = "Complaints"
    model = Complaint
    fields = ["subject", "full_name", "status", "created_at"]
    search_fields = ["subject", "full_name", "message"]
    filter_fields = ["status"]


class ContactManageView(DashboardListView):
    title = "Contact Messages"
    model = ContactMessage
    fields = ["subject", "full_name", "email", "is_resolved", "created_at"]
    search_fields = ["subject", "full_name", "email", "message"]
    filter_fields = ["is_resolved"]


class CleaningManageView(DashboardListView):
    title = "Cleaning"
    model = CleaningLog
    fields = ["facility", "cleaned_by", "cleaned_at", "notes"]

    def get_queryset(self):
        return CleaningLog.objects.select_related("facility", "cleaned_by")


class OfferManageView(DashboardListView):
    title = "Offers"
    model = Offer
    fields = ["title_tr", "discount_percent", "starts_at", "ends_at", "is_active"]


class PaymentManageView(DashboardListView):
    title = "Payments"
    model = Payment
    fields = ["user", "amount_tl", "provider", "status", "created_at"]
    search_fields = ["user__username", "external_reference"]
    filter_fields = ["provider", "status"]

    def get_queryset(self):
        return self.apply_common_filters(Payment.objects.select_related("user", "membership", "booking", "coupon"))


class MonthlyReportView(InternalAccessMixin, TemplateView):
    template_name = "dashboard/report.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(dashboard_metrics())
        context["top_services"] = Service.objects.annotate(total=Count("booking")).order_by("-total")[:8]
        return context


class ExportCSVView(InternalAccessMixin, View):
    def get(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="emfit-bookings.csv"'
        writer = csv.writer(response)
        writer.writerow(["Name", "Service", "Staff", "Date", "Time", "Status"])
        for booking in Booking.objects.select_related("service", "assigned_staff").order_by("-booking_date"):
            writer.writerow(
                [
                    booking.full_name,
                    booking.service,
                    booking.assigned_staff,
                    booking.booking_date,
                    booking.start_time,
                    booking.status,
                ]
            )
        return response


class DashboardActionView(InternalAccessMixin, View):
    def post(self, request, model_name, pk, action):
        if model_name == "booking":
            obj = get_object_or_404(Booking, pk=pk)
            if action in {"confirm", "complete", "cancel", "no_show"}:
                obj.status = {
                    "confirm": Booking.Status.CONFIRMED,
                    "complete": Booking.Status.COMPLETED,
                    "cancel": Booking.Status.CANCELLED,
                    "no_show": Booking.Status.NO_SHOW,
                }[action]
                obj.save(update_fields=["status", "updated_at"])
        elif model_name == "complaint" and action == "resolve":
            obj = get_object_or_404(Complaint, pk=pk)
            obj.status = Complaint.Status.RESOLVED
            obj.save(update_fields=["status", "updated_at"])
        elif model_name == "contact" and action == "resolve":
            obj = get_object_or_404(ContactMessage, pk=pk)
            obj.is_resolved = True
            obj.save(update_fields=["is_resolved"])
        elif model_name == "payment" and action == "paid":
            mark_payment_paid(get_object_or_404(Payment, pk=pk))
        return redirect(request.META.get("HTTP_REFERER", "dashboard"))
