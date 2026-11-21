
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.test import TestCase
from finance.forms import ExpenseForm, PaymentForm

from accounts.models import Business
from fleet.models import Truck, Driver
from operations.models import Trip, Customer
from finance.models import Expense, Payment


class LogisticsFinancialTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="test_owner",
            password="TestPassword123!"
        )

        self.business = Business.objects.create(
            name="Test Logistics",
            owner=self.owner
        )

        self.truck = Truck.objects.create(
            business=self.business,
            plate_number="TEST-001",
            truck_model="Sinotruk",
            capacity_tons=Decimal("20.00")
        )

        self.driver = Driver.objects.create(
            business=self.business,
            full_name="Test Driver",
            phone="0911000000",
            license_number="DL-001"
        )

        self.customer = Customer.objects.create(
            business=self.business,
            name="Test Customer",
            phone="0922000000"
        )

    def create_trip(self, status="delivered"):
        return Trip.objects.create(
            business=self.business,
            truck=self.truck,
            driver=self.driver,
            customer=self.customer,
            origin="Addis Ababa",
            destination="Adama",
            cargo_description="Construction materials",
            cargo_weight_tons=Decimal("15.00"),
            agreed_price=Decimal("250000.00"),
            broker_commission=Decimal("12000.00"),
            departure_date=date(2026, 11, 10),
            delivery_date=(
                date(2026, 11, 11)
                if status == "delivered"
                else None
            ),
            status=status
        )

    def test_delivered_trip_revenue(self):
        self.create_trip(status="delivered")
        self.create_trip(status="planned")

        revenue = (
            Trip.objects.filter(
                business=self.business,
                status="delivered"
            ).aggregate(total=Sum("agreed_price"))["total"]
            or Decimal("0.00")
        )

        self.assertEqual(
            revenue,
            Decimal("250000.00")
        )

    def test_estimated_profit(self):
        trip = self.create_trip()

        Expense.objects.create(
            business=self.business,
            trip=trip,
            category="fuel",
            amount=Decimal("45000.00"),
            expense_date=date(2026, 11, 10)
        )

        Expense.objects.create(
            business=self.business,
            trip=trip,
            category="driver",
            amount=Decimal("20000.00"),
            expense_date=date(2026, 11, 10)
        )

        Expense.objects.create(
            business=self.business,
            trip=trip,
            category="road",
            amount=Decimal("5000.00"),
            expense_date=date(2026, 11, 10)
        )

        Expense.objects.create(
            business=self.business,
            trip=trip,
            category="maintenance",
            amount=Decimal("10000.00"),
            expense_date=date(2026, 11, 10)
        )

        expenses = (
            Expense.objects.filter(
                business=self.business,
                trip=trip
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        estimated_profit = (
            trip.agreed_price
            - expenses
            - trip.broker_commission
        )

        self.assertEqual(
            expenses,
            Decimal("80000.00")
        )

        self.assertEqual(
            estimated_profit,
            Decimal("158000.00")
        )

    def test_cross_business_truck_rejected(self):
        other_owner = User.objects.create_user(
            username="other_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Other Logistics",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="OTHER-001",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        trip = Trip(
            business=self.business,
            truck=other_truck,
            driver=self.driver,
            customer=self.customer,
            origin="Addis Ababa",
            destination="Adama",
            cargo_description="Cement",
            cargo_weight_tons=Decimal("10.00"),
            agreed_price=Decimal("100000.00"),
            departure_date=date(2026, 11, 10),
            status="planned"
        )

        with self.assertRaises(ValidationError):
            trip.full_clean()

    def test_owner_can_access_own_truck(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            f"/trucks/{self.truck.id}/"
        )

        self.assertEqual(response.status_code, 200)

    def test_owner_cannot_access_other_business_truck(self):
        other_owner = User.objects.create_user(
            username="security_test_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Security Test Logistics",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="SEC-002",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        self.client.force_login(self.owner)

        response = self.client.get(
            f"/trucks/{other_truck.id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_monthly_report_excludes_other_business(self):
        other_owner = User.objects.create_user(
            username="report_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Private Company B",
            owner=other_owner
        )

        Truck.objects.create(
            business=other_business,
            plate_number="PRIVATE-999",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        self.client.force_login(self.owner)

        response = self.client.get(
            "/reports/monthly/",
            {"month": 11, "year": 2026}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "TEST-001")
        self.assertNotContains(response, "PRIVATE-999")

    def test_excel_export_excludes_other_business(self):
        other_owner = User.objects.create_user(
            username="excel_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Private Excel Company",
            owner=other_owner
        )

        Truck.objects.create(
            business=other_business,
            plate_number="SECRET-888",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        self.client.force_login(self.owner)

        response = self.client.get(
            "/reports/monthly/export/",
            {"month": 11, "year": 2026}
        )

        self.assertEqual(response.status_code, 200)

        from io import BytesIO
        from openpyxl import load_workbook

        workbook = load_workbook(
            BytesIO(response.content),
            read_only=True,
            data_only=True
        )

        try:
            sheet = workbook.active

            truck_plates = [
                row[0]
                for row in sheet.iter_rows(
                    min_row=5,
                    values_only=True
                )
            ]

            self.assertIn("TEST-001", truck_plates)
            self.assertNotIn("SECRET-888", truck_plates)
        finally:
            workbook.close()

    def test_payment_rejects_other_business_trip(self):
        other_owner = User.objects.create_user(
            username="payment_security_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Payment Security Company",
            owner=other_owner
        )

        trip = self.create_trip()

        payment = Payment(
            business=other_business,
            trip=trip,
            amount=Decimal("50000.00"),
            payment_method="bank",
            payment_date=date(2026, 11, 12)
        )

        with self.assertRaises(ValidationError):
            payment.full_clean()

    def test_expense_rejects_other_business_trip(self):
        other_owner = User.objects.create_user(
            username="expense_security_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Expense Security Company",
            owner=other_owner
        )

        trip = self.create_trip()

        expense = Expense(
            business=other_business,
            trip=trip,
            category="fuel",
            amount=Decimal("10000.00"),
            expense_date=date(2026, 11, 12)
        )

        with self.assertRaises(ValidationError):
            expense.full_clean()

    def test_payment_rejects_zero_and_negative_amounts(self):
        trip = self.create_trip()

        for amount in [
            Decimal("0.00"),
            Decimal("-100.00")
        ]:
            with self.subTest(amount=amount):
                payment = Payment(
                    business=self.business,
                    trip=trip,
                    amount=amount,
                    payment_method="cash",
                    payment_date=date(2026, 11, 12)
                )

                with self.assertRaises(ValidationError):
                    payment.full_clean()

    def test_expense_rejects_zero_and_negative_amounts(self):
        trip = self.create_trip()

        for amount in [
            Decimal("0.00"),
            Decimal("-100.00")
        ]:
            with self.subTest(amount=amount):
                expense = Expense(
                    business=self.business,
                    trip=trip,
                    category="fuel",
                    amount=amount,
                    expense_date=date(2026, 11, 12)
                )

                with self.assertRaises(ValidationError):
                    expense.full_clean()

    def test_expense_form_rejects_other_company_trip(self):
        other_owner = User.objects.create_user(
            username="expense_form_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Other Expense Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="EXP-999",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        other_driver = Driver.objects.create(
            business=other_business,
            full_name="Other Driver",
            phone="0911222333",
            license_number="DL-999"
        )

        other_customer = Customer.objects.create(
            business=other_business,
            name="Other Customer",
            phone="0911444555"
        )

        other_trip = Trip.objects.create(
            business=other_business,
            truck=other_truck,
            driver=other_driver,
            customer=other_customer,
            origin="Addis Ababa",
            destination="Hawassa",
            cargo_description="Cement",
            cargo_weight_tons=Decimal("15.00"),
            agreed_price=Decimal("100000.00"),
            departure_date=date(2026, 11, 10),
            status="planned"
        )

        form = ExpenseForm(
            data={
                "trip": other_trip.id,
                "category": "fuel",
                "amount": "10000.00",
                "description": "Fuel purchase",
                "expense_date": "2026-11-12",
            },
            business=self.business
        )

        self.assertFalse(form.is_valid())
        self.assertIn("trip", form.errors)

    def test_payment_form_rejects_other_company_trip(self):
        other_owner = User.objects.create_user(
            username="payment_form_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Other Payment Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="PAY-999",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        other_driver = Driver.objects.create(
            business=other_business,
            full_name="Payment Driver",
            phone="0911666777",
            license_number="DL-888"
        )

        other_customer = Customer.objects.create(
            business=other_business,
            name="Payment Customer",
            phone="0911888999"
        )

        other_trip = Trip.objects.create(
            business=other_business,
            truck=other_truck,
            driver=other_driver,
            customer=other_customer,
            origin="Addis Ababa",
            destination="Bahir Dar",
            cargo_description="Steel",
            cargo_weight_tons=Decimal("10.00"),
            agreed_price=Decimal("150000.00"),
            departure_date=date(2026, 11, 10),
            status="planned"
        )

        form = PaymentForm(
            data={
                "trip": other_trip.id,
                "amount": "50000.00",
                "payment_method": "bank",
                "payment_date": "2026-11-12",
                "reference_number": "TEST-123",
            },
            business=self.business
        )

        self.assertFalse(form.is_valid())
        self.assertIn("trip", form.errors)

    def test_expense_http_rejects_other_company_trip(self):
        other_owner = User.objects.create_user(
            username="http_expense_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="HTTP Expense Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="HTTP-EXP-001",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        other_driver = Driver.objects.create(
            business=other_business,
            full_name="HTTP Expense Driver",
            phone="0911000001",
            license_number="HTTP-DL-001"
        )

        other_customer = Customer.objects.create(
            business=other_business,
            name="HTTP Expense Customer",
            phone="0911000002"
        )

        other_trip = Trip.objects.create(
            business=other_business,
            truck=other_truck,
            driver=other_driver,
            customer=other_customer,
            origin="Addis Ababa",
            destination="Adama",
            cargo_description="Cement",
            cargo_weight_tons=Decimal("10.00"),
            agreed_price=Decimal("100000.00"),
            departure_date=date(2026, 11, 10),
        )

        self.client.force_login(self.owner)

        before = Expense.objects.count()

        response = self.client.post(
            "/expenses/add/",
            {
                "trip": other_trip.id,
                "category": "fuel",
                "amount": "10000.00",
                "description": "Unauthorized expense",
                "expense_date": "2026-11-12",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Expense.objects.count(), before)
        self.assertContains(response, "Select a valid choice")

    def test_payment_http_rejects_other_company_trip(self):
        other_owner = User.objects.create_user(
            username="http_payment_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="HTTP Payment Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="HTTP-PAY-001",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        other_driver = Driver.objects.create(
            business=other_business,
            full_name="HTTP Payment Driver",
            phone="0911000003",
            license_number="HTTP-DL-002"
        )

        other_customer = Customer.objects.create(
            business=other_business,
            name="HTTP Payment Customer",
            phone="0911000004"
        )

        other_trip = Trip.objects.create(
            business=other_business,
            truck=other_truck,
            driver=other_driver,
            customer=other_customer,
            origin="Addis Ababa",
            destination="Hawassa",
            cargo_description="Steel",
            cargo_weight_tons=Decimal("12.00"),
            agreed_price=Decimal("150000.00"),
            departure_date=date(2026, 11, 10),
        )

        self.client.force_login(self.owner)

        before = Payment.objects.count()

        response = self.client.post(
            "/payments/add/",
            {
                "trip": other_trip.id,
                "amount": "50000.00",
                "payment_method": "bank",
                "payment_date": "2026-11-12",
                "reference_number": "UNAUTHORIZED-001",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Payment.objects.count(), before)
        self.assertContains(response, "Select a valid choice")

    def test_payment_save_rejects_other_business(self):
        other_owner = User.objects.create_user(
            username="save_payment_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Payment Save Test",
            owner=other_owner
        )

        trip = self.create_trip()

        payment = Payment(
            business=other_business,
            trip=trip,
            amount=Decimal("50000.00"),
            payment_method="bank",
            payment_date=date(2026, 11, 12)
        )

        with self.assertRaises(ValidationError):
            payment.save()

        self.assertFalse(
            Payment.objects.filter(
                business=other_business,
                trip=trip
            ).exists()
        )

    def test_expense_save_rejects_other_business(self):
        other_owner = User.objects.create_user(
            username="save_expense_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Expense Save Test",
            owner=other_owner
        )

        trip = self.create_trip()

        expense = Expense(
            business=other_business,
            trip=trip,
            category="fuel",
            amount=Decimal("10000.00"),
            expense_date=date(2026, 11, 12)
        )

        with self.assertRaises(ValidationError):
            expense.save()

        self.assertFalse(
            Expense.objects.filter(
                business=other_business,
                trip=trip
            ).exists()
        )

    def test_trip_save_rejects_other_company_truck(self):
        other_owner = User.objects.create_user(
            username="trip_security_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Other Truck Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="SEC-TRUCK-001",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        trip = Trip(
            business=self.business,
            truck=other_truck,
            driver=self.driver,
            customer=self.customer,
            origin="Addis Ababa",
            destination="Hawassa",
            cargo_description="Cement",
            cargo_weight_tons=Decimal("15.00"),
            agreed_price=Decimal("100000.00"),
            departure_date=date(2026, 11, 20)
        )

        with self.assertRaises(ValidationError):
            trip.save()

        self.assertFalse(
            Trip.objects.filter(
                business=self.business,
                truck=other_truck
            ).exists()
        )

    def test_trip_save_rejects_invalid_financial_values(self):
        trip = Trip(
            business=self.business,
            truck=self.truck,
            driver=self.driver,
            customer=self.customer,
            origin="Addis Ababa",
            destination="Adama",
            cargo_description="Steel",
            cargo_weight_tons=Decimal("10.00"),
            agreed_price=Decimal("-5000.00"),
            broker_commission=Decimal("-100.00"),
            departure_date=date(2026, 11, 20)
        )

        with self.assertRaises(ValidationError):
            trip.save()

        self.assertFalse(
            Trip.objects.filter(
                business=self.business,
                agreed_price=Decimal("-5000.00")
            ).exists()
        )

    def test_trip_http_rejects_other_company_truck(self):
        other_owner = User.objects.create_user(
            username="trip_http_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Other Trip Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="HTTP-TRUCK-999",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        self.client.force_login(self.owner)

        before = Trip.objects.count()

        response = self.client.post(
            "/trips/add/",
            {
                "truck": other_truck.id,
                "driver": self.driver.id,
                "broker": "",
                "customer": self.customer.id,
                "origin": "Addis Ababa",
                "destination": "Hawassa",
                "cargo_description": "Cement",
                "cargo_weight_tons": "15.00",
                "agreed_price": "100000.00",
                "broker_commission": "5000.00",
                "departure_date": "2026-11-20",
                "delivery_date": "",
                "status": "planned",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Trip.objects.count(),
            before
        )

        self.assertIn(
            "truck",
            response.context["form"].errors
        )

    def test_trip_list_shows_only_own_company_trips(self):
        own_trip = self.create_trip()

        other_owner = User.objects.create_user(
            username="trip_list_other_owner",
            password="TestPassword123!"
        )

        other_business = Business.objects.create(
            name="Other Trip List Company",
            owner=other_owner
        )

        other_truck = Truck.objects.create(
            business=other_business,
            plate_number="OTHER-TRIP-999",
            truck_model="Volvo",
            capacity_tons=Decimal("20.00")
        )

        other_driver = Driver.objects.create(
            business=other_business,
            full_name="Other Trip Driver",
            phone="0911000011",
            license_number="OTHER-DL-999"
        )

        other_customer = Customer.objects.create(
            business=other_business,
            name="Other Trip Customer",
            phone="0911000012"
        )

        other_trip = Trip.objects.create(
            business=other_business,
            truck=other_truck,
            driver=other_driver,
            customer=other_customer,
            origin="Bahir Dar",
            destination="Gondar",
            cargo_description="Other company cargo",
            cargo_weight_tons=Decimal("10.00"),
            agreed_price=Decimal("80000.00"),
            departure_date=date(2026, 11, 20)
        )

        self.client.force_login(self.owner)

        response = self.client.get("/trips/")

        self.assertEqual(response.status_code, 200)

        self.assertIn(own_trip, response.context["trips"])
        self.assertNotIn(other_trip, response.context["trips"])
