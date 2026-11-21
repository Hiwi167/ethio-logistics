
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect

from accounts.models import Business
from .models import Trip
from .forms import TripForm


def get_owner_business(user):
    businesses = Business.objects.filter(owner=user)

    if businesses.count() != 1:
        raise PermissionDenied(
            "Your account must own exactly one business."
        )

    return businesses.get()


@login_required
def trip_list(request):
    business = get_owner_business(request.user)

    trips = Trip.objects.filter(
        business=business
    ).select_related(
        "truck", "driver", "customer"
    ).order_by("-id")

    return render(
        request,
        "operations/trip_list.html",
        {
            "business": business,
            "trips": trips,
        }
    )


@login_required
def add_trip(request):
    business = get_owner_business(request.user)

    if request.method == "POST":
        form = TripForm(
            request.POST,
            business=business
        )

        if form.is_valid():
            trip = form.save(commit=False)
            trip.business = business
            trip.full_clean()
            trip.save()

            return redirect("trip_list")

    else:
        form = TripForm(business=business)

    return render(
        request,
        "operations/add_trip.html",
        {
            "business": business,
            "form": form,
        }
    )
