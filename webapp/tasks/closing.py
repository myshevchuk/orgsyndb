"""Task closure states and messages about flask rests."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from django.utils.formats import number_format
from django.utils.translation import gettext as _

from inventory.models import VesselMovement, shown
from tasks.models import State

if TYPE_CHECKING:
    from inventory.bookings import Rest

CLOSED = (State.ENDED, State.FAILED, State.CANCELLED)


def amounts(entries: Iterable[VesselMovement | Rest]) -> str:
    """List each flask and its amount in the flask's unit."""
    return ", ".join(
        f"{entry.vessel} "
        f"{number_format(shown(entry.amount, entry.vessel.unit))} "
        f"{entry.vessel.unit_label}" for entry in entries)


def disposal_warning(state: str, rests: Iterable[Rest]) -> str:
    """Name the resulting task STATE and the RESTS it will dispose of."""
    return _("Closing as %(state)s will dispose of %(amounts)s.") % {
        "state": State(state).label, "amounts": amounts(rests)}
