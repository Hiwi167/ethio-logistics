
from django.shortcuts import redirect
from .forms import ExpenseForm, PaymentForm
from decimal import Decimal
from datetime import date
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.http import HttpResponse

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import render


from accounts.models import Business
from operations.models import Trip
from finance.models import Expense, Payment
from fleet.models import Truck


@login_required
def dashboard(request):
    businesses = Business.objects.filter(owner=request.user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    business = businesses.get()
    zero = Decimal("0.00")

    all_trips = Trip.objects.filter(
        business=business
    )

    delivered_trips = all_trips.filter(
        status="delivered"
    )

    pending_trips = all_trips.filter(
        status__in=[
            "planned",
            "loading",
            "in_transit",
        ]
    )

    # Revenue earned from delivered trips only.
    earned_revenue = (
        delivered_trips.aggregate(
            total=Sum("agreed_price")
        )["total"] or zero
    )

    # Agreed value of trips not yet delivered.
    pending_revenue = (
        pending_trips.aggregate(
            total=Sum("agreed_price")
        )["total"] or zero
    )

    # Commission allocated to delivered trips.
    total_commission = (
        delivered_trips.aggregate(
            total=Sum("broker_commission")
        )["total"] or zero
    )

    # All actual operating expenses.
    total_expenses = (
        Expense.objects.filter(
            business=business,
            trip__business=business
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    # All customer payments, including advances.
    total_payments = (
        Payment.objects.filter(
            business=business,
            trip__business=business
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    # Payments allocated to delivered trips.
    delivered_payments = (
        Payment.objects.filter(
            business=business,
            trip__business=business,
            trip__status="delivered"
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    # Payments received for unfinished trips.
    customer_advances = (
        Payment.objects.filter(
            business=business,
            trip__business=business,
            trip__status__in=[
                "planned",
                "loading",
                "in_transit",
            ]
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    # Calculate outstanding and overpayment per delivered trip.
    outstanding_balance = zero
    overpayment = zero

    for trip in delivered_trips:
        trip_payments = (
            Payment.objects.filter(
                business=business,
                trip=trip
            ).aggregate(
                total=Sum("amount")
            )["total"] or zero
        )

        balance = trip.agreed_price - trip_payments

        if balance > zero:
            outstanding_balance += balance
        elif balance < zero:
            overpayment += abs(balance)

    estimated_profit = (
        earned_revenue
        - total_expenses
        - total_commission
    )

    recent_trips = all_trips.select_related(
        "truck",
        "driver"
    ).order_by("-id")[:10]

    # Cash flow: money received minus money spent.
    net_cash_flow = total_payments - total_expenses

    # Expense breakdown by category.
    expense_categories = {
        "fuel": zero,
        "driver": zero,
        "road": zero,
        "maintenance": zero,
        "other": zero,
    }

    category_totals = (
        Expense.objects.filter(
            business=business,
            trip__business=business
        )
        .values("category")
        .annotate(total=Sum("amount"))
    )

    for item in category_totals:
        expense_categories[item["category"]] = item["total"]

    fuel_expenses = expense_categories["fuel"]
    driver_expenses = expense_categories["driver"]
    road_expenses = expense_categories["road"]
    maintenance_expenses = expense_categories["maintenance"]
    other_expenses = expense_categories["other"]

    context = {
        "business": business,
        "earned_revenue": earned_revenue,
        "pending_revenue": pending_revenue,
        "total_revenue": earned_revenue,
        "total_expenses": total_expenses,
        "total_commission": total_commission,
        "total_payments": total_payments,
        "customer_advances": customer_advances,
        "estimated_profit": estimated_profit,
        "outstanding_balance": outstanding_balance,
        "overpayment": overpayment,
        "trips": recent_trips,
        "net_cash_flow": net_cash_flow,
        "fuel_expenses": fuel_expenses,
        "driver_expenses": driver_expenses,
        "road_expenses": road_expenses,
        "maintenance_expenses": maintenance_expenses,
        "other_expenses": other_expenses,
    }

    return render(
        request,
        "finance/dashboard.html",
        context
    )


@login_required
def add_expense(request):
    businesses = Business.objects.filter(owner=request.user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    business = businesses.get()

    if request.method == "POST":
        form = ExpenseForm(request.POST, business=business)

        if form.is_valid():
            expense = form.save(commit=False)
            expense.business = business
            expense.full_clean()
            expense.save()
            return redirect("dashboard")
    else:
        form = ExpenseForm(business=business)

    return render(
        request,
        "finance/add_expense.html",
        {"form": form, "business": business}
    )


@login_required
def add_payment(request):
    businesses = Business.objects.filter(owner=request.user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    business = businesses.get()

    if request.method == "POST":
        form = PaymentForm(request.POST, business=business)

        if form.is_valid():
            payment = form.save(commit=False)
            payment.business = business
            payment.full_clean()
            payment.save()
            return redirect("dashboard")
    else:
        form = PaymentForm(business=business)

    return render(
        request,
        "finance/add_payment.html",
        {"form": form, "business": business}
    )


@login_required
def truck_profit_report(request):
    businesses = Business.objects.filter(owner=request.user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    business = businesses.get()

    trucks = Truck.objects.filter(
        business=business
    ).order_by("plate_number")

    zero = Decimal("0.00")
    report = []

    for truck in trucks:
        trips = Trip.objects.filter(
            business=business,
            truck=truck
        )

        delivered_trips = trips.filter(
            status="delivered"
        )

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

        expenses = (
            Expense.objects.filter(
                business=business,
                trip__business=business,
                trip__truck=truck
            ).aggregate(
                total=Sum("amount")
            )["total"] or zero
        )

        payments = (
            Payment.objects.filter(
                business=business,
                trip__business=business,
                trip__truck=truck
            ).aggregate(
                total=Sum("amount")
            )["total"] or zero
        )

        outstanding = zero
        overpayment = zero
        customer_advances = zero

        # Calculate balances separately for each trip.
        for trip in trips:
            trip_payments = (
                Payment.objects.filter(
                    business=business,
                    trip=trip
                ).aggregate(
                    total=Sum("amount")
                )["total"] or zero
            )

            if trip.status == "delivered":
                balance = trip.agreed_price - trip_payments

                if balance > zero:
                    outstanding += balance
                elif balance < zero:
                    overpayment += abs(balance)

            elif trip.status in [
                "planned",
                "loading",
                "in_transit"
            ]:
                customer_advances += trip_payments

        report.append({
            "truck": truck,
            "trip_count": trips.count(),
            "revenue": revenue,
            "expenses": expenses,
            "commission": commission,
            "payments": payments,
            "profit": revenue - expenses - commission,
            "outstanding": outstanding,
            "overpayment": overpayment,
            "customer_advances": customer_advances,
        })

    return render(
        request,
        "finance/truck_profit_report.html",
        {
            "business": business,
            "report": report,
        }
    )


@login_required
def monthly_truck_report(request):
    businesses = Business.objects.filter(owner=request.user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    business = businesses.get()
    today = timezone.localdate()

    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        selected_month = date(year, month, 1)
    except (ValueError, OverflowError):
        selected_month = date(today.year, today.month, 1)

    year = selected_month.year
    month = selected_month.month

    trucks = Truck.objects.filter(
        business=business
    ).order_by("plate_number")

    zero = Decimal("0.00")
    report = []

    totals = {
        "revenue": zero,
        "commission": zero,
        "expenses": zero,
        "payments": zero,
        "fuel": zero,
        "driver": zero,
        "road": zero,
        "maintenance": zero,
        "other": zero,
    }

    for truck in trucks:

        # Revenue is recognized in the delivery month.
        trips = Trip.objects.filter(
            business=business,
            truck=truck,
            status="delivered",
            delivery_date__year=year,
            delivery_date__month=month,
        )

        revenue = (
            trips.aggregate(total=Sum("agreed_price"))["total"]
            or zero
        )

        commission = (
            trips.aggregate(total=Sum("broker_commission"))["total"]
            or zero
        )

        # Expenses are recorded by expense date.
        expense_queryset = Expense.objects.filter(
            business=business,
            trip__business=business,
            trip__truck=truck,
            expense_date__year=year,
            expense_date__month=month,
        )

        expenses = (
            expense_queryset.aggregate(total=Sum("amount"))["total"]
            or zero
        )

        categories = {
            "fuel": zero,
            "driver": zero,
            "road": zero,
            "maintenance": zero,
            "other": zero,
        }

        category_rows = (
            expense_queryset
            .values("category")
            .annotate(total=Sum("amount"))
        )

        for item in category_rows:
            if item["category"] in categories:
                categories[item["category"]] = item["total"]

        # Payments are recorded by payment date.
        payments = (
            Payment.objects.filter(
                business=business,
                trip__business=business,
                trip__truck=truck,
                payment_date__year=year,
                payment_date__month=month,
            ).aggregate(total=Sum("amount"))["total"]
            or zero
        )

        net_cash_flow = payments - expenses
        estimated_profit = revenue - expenses - commission

        report.append({
            "truck": truck,
            "trip_count": trips.count(),
            "revenue": revenue,
            "expenses": expenses,
            "commission": commission,
            "payments": payments,
            "estimated_profit": estimated_profit,
            "net_cash_flow": net_cash_flow,
            "fuel": categories["fuel"],
            "driver": categories["driver"],
            "road": categories["road"],
            "maintenance": categories["maintenance"],
            "other": categories["other"],
        })

        totals["revenue"] += revenue
        totals["commission"] += commission
        totals["expenses"] += expenses
        totals["payments"] += payments

        for category in categories:
            totals[category] += categories[category]

    totals["estimated_profit"] = (
        totals["revenue"]
        - totals["expenses"]
        - totals["commission"]
    )

    totals["net_cash_flow"] = (
        totals["payments"] - totals["expenses"]
    )

    return render(
        request,
        "finance/monthly_truck_report.html",
        {
            "business": business,
            "report": report,
            "totals": totals,
            "selected_year": year,
            "selected_month": month,
            "month_name": selected_month.strftime("%B"),
            "months": [
                (number, date(2000, number, 1).strftime("%B"))
                for number in range(1, 13)
            ],
        }
    )


@login_required
def export_monthly_report(request):
    businesses = Business.objects.filter(owner=request.user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    business = businesses.get()
    today = timezone.localdate()

    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        selected_month = date(year, month, 1)
    except (ValueError, OverflowError):
        selected_month = date(today.year, today.month, 1)

    year = selected_month.year
    month = selected_month.month
    zero = Decimal("0.00")

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Monthly Financial Report"

    sheet.append([business.name + " - Monthly Financial Report"])
    sheet.append([selected_month.strftime("%B %Y")])
    sheet.append([])

    headers = [
        "Truck",
        "Delivered Trips",
        "Revenue (ETB)",
        "Payments (ETB)",
        "Fuel (ETB)",
        "Driver (ETB)",
        "Road (ETB)",
        "Maintenance (ETB)",
        "Other (ETB)",
        "Total Expenses (ETB)",
        "Commission (ETB)",
        "Estimated Profit (ETB)",
        "Net Cash Flow (ETB)",
    ]

    sheet.append(headers)

    totals = {
        "revenue": zero,
        "payments": zero,
        "fuel": zero,
        "driver": zero,
        "road": zero,
        "maintenance": zero,
        "other": zero,
        "expenses": zero,
        "commission": zero,
        "estimated_profit": zero,
        "net_cash_flow": zero,
    }

    trucks = Truck.objects.filter(
        business=business
    ).order_by("plate_number")

    for truck in trucks:
        trips = Trip.objects.filter(
            business=business,
            truck=truck,
            status="delivered",
            delivery_date__year=year,
            delivery_date__month=month,
        )

        revenue = (
            trips.aggregate(total=Sum("agreed_price"))["total"]
            or zero
        )

        commission = (
            trips.aggregate(total=Sum("broker_commission"))["total"]
            or zero
        )

        expense_queryset = Expense.objects.filter(
            business=business,
            trip__business=business,
            trip__truck=truck,
            expense_date__year=year,
            expense_date__month=month,
        )

        expenses = (
            expense_queryset.aggregate(total=Sum("amount"))["total"]
            or zero
        )

        categories = {
            "fuel": zero,
            "driver": zero,
            "road": zero,
            "maintenance": zero,
            "other": zero,
        }

        for item in expense_queryset.values("category").annotate(
            total=Sum("amount")
        ):
            if item["category"] in categories:
                categories[item["category"]] = item["total"]

        payments = (
            Payment.objects.filter(
                business=business,
                trip__business=business,
                trip__truck=truck,
                payment_date__year=year,
                payment_date__month=month,
            ).aggregate(total=Sum("amount"))["total"]
            or zero
        )

        estimated_profit = revenue - expenses - commission
        net_cash_flow = payments - expenses

        values = {
            "revenue": revenue,
            "payments": payments,
            "expenses": expenses,
            "commission": commission,
            "estimated_profit": estimated_profit,
            "net_cash_flow": net_cash_flow,
            **categories,
        }

        sheet.append([
            truck.plate_number,
            trips.count(),
            *[
                float(value)
                for value in [
                    revenue,
                    payments,
                    categories["fuel"],
                    categories["driver"],
                    categories["road"],
                    categories["maintenance"],
                    categories["other"],
                    expenses,
                    commission,
                    estimated_profit,
                    net_cash_flow,
                ]
            ],
        ])

        for key in totals:
            totals[key] += values[key]

    sheet.append([
        "TOTAL",
        "",
        *[
            float(totals[key])
            for key in [
                "revenue",
                "payments",
                "fuel",
                "driver",
                "road",
                "maintenance",
                "other",
                "expenses",
                "commission",
                "estimated_profit",
                "net_cash_flow",
            ]
        ],
    ])

    # Format header row.
    for cell in sheet[4]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = PatternFill(
            start_color="245D78",
            end_color="245D78",
            fill_type="solid"
        )
        cell.alignment = Alignment(horizontal="center")

    # Format numeric columns and totals.
    for row in sheet.iter_rows(min_row=5):
        for cell in row[2:]:
            cell.number_format = '#,##0.00;[Red](#,##0.00)'

    for cell in sheet[sheet.max_row]:
        cell.font = Font(bold=True)

    sheet.freeze_panes = "C5"
    sheet.auto_filter.ref = f"A4:M{sheet.max_row - 1}"

    widths = {
        "A": 20, "B": 18, "C": 20,
        "D": 20, "E": 18, "F": 18,
        "G": 18, "H": 20, "I": 18,
        "J": 24, "K": 20, "L": 24,
        "M": 24,
    }

    for column, width in widths.items():
        sheet.column_dimensions[column].width = width

    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    filename = f"monthly_financial_report_{year}_{month:02d}.xlsx"
    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    workbook.save(response)
    return response
