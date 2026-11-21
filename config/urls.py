
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views

from finance.views import dashboard
from fleet.views import (
    truck_list,
    add_truck,
    truck_detail,
    driver_list,
    add_driver,
    edit_driver,
    driver_detail,
)
from operations.views import trip_list, add_trip
from finance.views import add_expense, add_payment, truck_profit_report
from finance.views import monthly_truck_report
from finance.views import export_monthly_report

urlpatterns = [
    path("admin/", admin.site.urls),

    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login"
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(
            next_page="login"
        ),
        name="logout"
    ),

    path(
        "dashboard/",
        dashboard,
        name="dashboard"
    ),
    path("trucks/", truck_list, name="truck_list"),
    path("trucks/add/", add_truck, name="add_truck"),
    path("trips/", trip_list, name="trip_list"),
    path("trips/add/", add_trip, name="add_trip"),
    path("expenses/add/", add_expense, name="add_expense"),
    path("payments/add/", add_payment, name="add_payment"),
    path(
    "reports/trucks/",
    truck_profit_report,
    name="truck_profit_report"
),
    path(
    "reports/monthly/",
    monthly_truck_report,
    name="monthly_truck_report"
),
    path(
    "trucks/<int:truck_id>/",
    truck_detail,
    name="truck_detail"
),
    path("drivers/", driver_list, name="driver_list"),
    path("drivers/add/", add_driver, name="add_driver"),
    path(
    "drivers/<int:driver_id>/edit/",
    edit_driver,
    name="edit_driver"
),


    path(
     "drivers/<int:driver_id>/",
       driver_detail,
      name="driver_detail"
),
   path(
    "reports/monthly/export/",
    export_monthly_report,
    name="export_monthly_report",
),


]
