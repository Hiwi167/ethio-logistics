
from datetime import date
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from accounts.models import Business
from operations.models import Trip
from finance.models import Expense, Payment

from .models import Truck, Driver
from .forms import TruckForm, DriverForm

def get_owner_business(user):
    businesses = Business.objects.filter(owner=user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    return businesses.get()


@login_required
def truck_list(request):
    business = get_owner_business(request.user)

    trucks = Truck.objects.filter(
        business=business
    ).order_by("plate_number")

    return render(
        request,
        "fleet/truck_list.html",
        {
            "business": business,
            "trucks": trucks,
        }
    )


@login_required
def add_truck(request):
    business = get_owner_business(request.user)

    if request.method == "POST":
        form = TruckForm(request.POST)

        if form.is_valid():
            truck = form.save(commit=False)
            truck.business = business
            truck.full_clean()
            truck.save()

            return redirect("truck_list")
    else:
        form = TruckForm()

    return render(
        request,
        "fleet/add_truck.html",
        {
            "form": form,
            "business": business,
        }
    )


@login_required
def truck_detail(request, truck_id):
    business = get_owner_business(request.user)

    truck = get_object_or_404(
        Truck,
        id=truck_id,
        business=business
    )

    trips = Trip.objects.filter(
        business=business,
        truck=truck
    ).select_related(
        "driver",
        "customer"
    ).order_by("-id")

    zero = Decimal("0.00")

    # Only delivered trips count as earned revenue.
    delivered_trips = trips.filter(status="delivered")

    revenue = (
        delivered_trips.aggregate(
            total=Sum("agreed_price")
        )["total"] or zero
    )

    commission = (
        delivered_trips.aggregate(
            total=Sum("broker_commission")
        )["total"] or zero
    )

    # Include actual expenses for all trip statuses.
    expenses = (
        Expense.objects.filter(
            business=business,
            trip__business=business,
            trip__truck=truck
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    # Include payments and advances for all trip statuses.
    payments = (
        Payment.objects.filter(
            business=business,
            trip__business=business,
            trip__truck=truck
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    # Prepare financial chart for the last six months.
    today = date.today()

    chart_labels = []
    chart_revenue = []
    chart_expenses = []
    chart_commission = []
    chart_profit = []

    for offset in range(5, -1, -1):
        year = today.year
        month = today.month - offset

        while month <= 0:
            month += 12
            year -= 1

        month_start = date(year, month, 1)
        chart_labels.append(
            month_start.strftime("%b %Y")
        )

        monthly_delivered_trips = Trip.objects.filter(
            business=business,
            truck=truck,
            status="delivered",
            delivery_date__year=year,
            delivery_date__month=month
        )

        monthly_revenue = (
            monthly_delivered_trips.aggregate(
                total=Sum("agreed_price")
            )["total"] or zero
        )

        monthly_commission = (
            monthly_delivered_trips.aggregate(
                total=Sum("broker_commission")
            )["total"] or zero
        )

        
        monthly_expenses = (
            Expense.objects.filter(
                business=business,
                trip__business=business,
                trip__truck=truck,
                expense_date__year=year,
                expense_date__month=month
            ).aggregate(
                total=Sum("amount")
            )["total"] or zero
        )


        monthly_profit = (
            monthly_revenue
            - monthly_expenses
            - monthly_commission
        )

        chart_revenue.append(float(monthly_revenue))
        chart_expenses.append(float(monthly_expenses))
        chart_commission.append(float(monthly_commission))
        chart_profit.append(float(monthly_profit))

    context = {
        "business": business,
        "truck": truck,
        "trips": trips,
        "revenue": revenue,
        "expenses": expenses,
        "commission": commission,
        "payments": payments,
        "estimated_profit": (
            revenue - expenses - commission
        ),
        "outstanding": revenue - payments,
        "chart_labels": chart_labels,
        "chart_revenue": chart_revenue,
        "chart_expenses": chart_expenses,
        "chart_commission": chart_commission,
        "chart_profit": chart_profit,
    }

    return render(
        request,
        "fleet/truck_detail.html",
        context
    )

@login_required
def driver_list(request):
    business = get_owner_business(request.user)

    drivers = Driver.objects.filter(
        business=business
    ).order_by("full_name")

    return render(
        request,
        "fleet/driver_list.html",
        {
            "business": business,
            "drivers": drivers,
        }
    )


@login_required
def add_driver(request):
    business = get_owner_business(request.user)

    if request.method == "POST":
        form = DriverForm(request.POST)

        if form.is_valid():
            driver = form.save(commit=False)
            driver.business = business
            driver.full_clean()
            driver.save()

            return redirect("driver_list")

    else:
        form = DriverForm()

    return render(
        request,
        "fleet/add_driver.html",
        {
            "business": business,
            "form": form,
        }
    )

@login_required
def edit_driver(request, driver_id):
    business = get_owner_business(request.user)

    driver = get_object_or_404(
        Driver,
        id=driver_id,
        business=business
    )

    if request.method == "POST":
        form = DriverForm(
            request.POST,
            instance=driver
        )

        if form.is_valid():
            updated_driver = form.save(commit=False)
            updated_driver.business = business
            updated_driver.full_clean()
            updated_driver.save()

            return redirect("driver_list")

    else:
        form = DriverForm(instance=driver)

    return render(
        request,
        "fleet/edit_driver.html",
        {
            "business": business,
            "driver": driver,
            "form": form,
        }
    )

@login_required
def driver_detail(request, driver_id):
    business = get_owner_business(request.user)

    driver = get_object_or_404(
        Driver,
        id=driver_id,
        business=business
    )

    trips = Trip.objects.filter(
        business=business,
        driver=driver
    ).select_related(
        "truck",
        "customer"
    ).order_by("-id")

    zero = Decimal("0.00")

    completed_trips = trips.filter(
        status="delivered"
    )

    total_revenue = (
        completed_trips.aggregate(
            total=Sum("agreed_price")
        )["total"] or zero
    )

    total_commission = (
        completed_trips.aggregate(
            total=Sum("broker_commission")
        )["total"] or zero
    )

    total_expenses = (
        Expense.objects.filter(
            business=business,
            trip__business=business,
            trip__driver=driver
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    context = {
        "business": business,
        "driver": driver,
        "trips": trips,
        "total_trips": trips.count(),
        "completed_count": completed_trips.count(),
        "active_count": trips.filter(
            status__in=[
                "planned",
                "loading",
                "in_transit"
            ]
        ).count(),
        "total_revenue": total_revenue,
        "total_expenses": total_expenses,
        "total_commission": total_commission,
        "estimated_profit": (
            total_revenue
            - total_expenses
            - total_commission
        ),
    }

    return render(
        request,
        "fleet/driver_detail.html",
        context
    )
