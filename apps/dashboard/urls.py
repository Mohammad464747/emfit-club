from django.urls import path

from . import views

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("bookings/", views.BookingManageView.as_view(), name="dashboard_bookings"),
    path("memberships/", views.MembershipManageView.as_view(), name="dashboard_memberships"),
    path("complaints/", views.ComplaintManageView.as_view(), name="dashboard_complaints"),
    path("contacts/", views.ContactManageView.as_view(), name="dashboard_contacts"),
    path("cleaning/", views.CleaningManageView.as_view(), name="dashboard_cleaning"),
    path("offers/", views.OfferManageView.as_view(), name="dashboard_offers"),
    path("payments/", views.PaymentManageView.as_view(), name="dashboard_payments"),
    path("reports/monthly/", views.MonthlyReportView.as_view(), name="dashboard_monthly_report"),
    path("export/bookings.csv", views.ExportCSVView.as_view(), name="dashboard_export_bookings"),
    path(
        "action/<str:model_name>/<int:pk>/<str:action>/", views.DashboardActionView.as_view(), name="dashboard_action"
    ),
]
