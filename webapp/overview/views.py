"""The overview at /lab/."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from inventory.figures import ConsumptionBatch
from overview import figures
from overview.chart import chart
from planning.plan import Plan


def overview(request: HttpRequest) -> HttpResponse:
    """Show the overview: the summary, the next syntheses, the
    deliveries per month and the lists of the current year."""
    today = timezone.localdate()
    batch = ConsumptionBatch.load()
    plan = Plan(today, batch=batch)
    items = figures.end_products()
    deliveries = figures.delivered(batch.all_deliveries)
    months = figures.months_ending(today)
    return render(request, "overview/overview.html", {
        "summary": figures.summary(today, plan, items, deliveries,
                                   batch=batch),
        "next": figures.next_syntheses(plan),
        "chart": chart(
            months, figures.per_month(deliveries, months),
            figures.per_month(deliveries, [(year - 1, month)
                                           for year, month in months])),
        "requested": figures.most_requested(deliveries, today.year, items),
        "recipients": figures.recipients(deliveries, today.year),
        "latest": figures.latest_notes(),
        "year": today.year,
    })
