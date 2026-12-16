"""Every change of an item's quantity or a vessel's amount, and the
records that go with it.

Each booking runs in one transaction. A share of an item, which is the
containers of one batch or of unknown batch, and a vessel's amount change
by one conditional ``UPDATE`` of the row, which names the condition the
change needs, such as ``quantity >= n``, and is read back in the same
transaction; the value an instance passed in holds is never trusted. An
item's quantity changes by the same amount as the share, in the same
transaction, so that it is always the sum of the item's shares. Two
bookings prepared from the same share therefore never take more than it
holds. A booking that changes several rows locks orders first, then items,
then vessels, each in the order of their IDs, and does so before it reads
a share or a vessel, so that two bookings never wait for each other and
a booking reads what the booking before it stored. A booking that is
refused raises Refused and changes nothing; so does one that meets a
unique violation, such as a concurrent first booking into one share
would cause.

Recording a batch from an order run and every booking on a flask lock the
row of the order and check in the booking's transaction that the order is
planned or running, so that a booking prepared while the order was open
and stored after it closed is refused. A closure of the order takes the
same lock.
"""

from inventory.bookings.articles import (NUMBER_TAKEN, assign_article_number,
                                         create_article, number_taken,
                                         set_category)
from inventory.bookings.common import (COLLIDED, OTHER_SUBSTANCE,
                                       RECIPIENT_REQUIRED, TAKEN, Refused,
                                       takes_bookings)
from inventory.bookings.deliveries import (NOTE_NUMBER_TAKEN,
                                           book_historical_note, book_open,
                                           collect_note, open_deliveries,
                                           reverse_historical)
from inventory.bookings.flasks import (FlaskRestRefused, Rest,
                                       book_flask_closure, check_flask_closure,
                                       close_flasks, confirmation, flask_rests)
from inventory.bookings.items import (correct, create_item, enter_consumption,
                                      fill, has_begun, held_quarters, reverse)
from inventory.bookings.vessels import (correct_vessel, dispose, open_vessel,
                                        record_batch, reverse_withdrawal,
                                        transfer, withdraw)

__all__ = [
    "COLLIDED", "NOTE_NUMBER_TAKEN", "NUMBER_TAKEN", "OTHER_SUBSTANCE",
    "RECIPIENT_REQUIRED", "TAKEN", "FlaskRestRefused", "Refused", "Rest",
    "assign_article_number", "book_flask_closure", "book_historical_note",
    "book_open", "check_flask_closure", "close_flasks", "collect_note",
    "confirmation", "correct", "correct_vessel", "create_article",
    "create_item", "dispose", "enter_consumption", "fill", "flask_rests",
    "has_begun", "held_quarters", "number_taken", "open_deliveries",
    "open_vessel", "record_batch", "reverse", "reverse_historical",
    "reverse_withdrawal", "set_category", "takes_bookings", "transfer",
    "withdraw",
]
