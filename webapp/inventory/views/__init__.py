"""The inventory's lists, pages and forms."""

from inventory.views.article_list import article_detail, article_list
from inventory.views.articles import article_number, article_page
from inventory.views.batches import (batch_detail, batch_edit, batch_list,
                                     batch_new, batch_page)
from inventory.views.bulk import bulk_detail, bulk_list
from inventory.views.categories import (chemical_detail, chemical_list,
                                        chemical_lot_detail,
                                        intermediate_detail,
                                        intermediate_list,
                                        intermediate_lot_detail)
from inventory.views.common import LIST
from inventory.views.items import (item_consumption, item_correct,
                                   item_detail, item_edit, item_fill,
                                   item_list, item_new, item_page,
                                   movement_reverse)
from inventory.views.notes import (note_collect, note_detail, note_edit,
                                   note_list, note_new, note_page,
                                   note_reverse, open_list, open_new)
from inventory.views.vessels import (vessel_correct, vessel_detail,
                                     vessel_edit, vessel_list,
                                     vessel_movement_reverse, vessel_new,
                                     vessel_page, vessel_transfer,
                                     vessel_withdraw)

__all__ = [
    "article_detail",
    "article_list",
    "article_number",
    "LIST",
    "article_page",
    "batch_detail",
    "batch_edit",
    "batch_list",
    "batch_new",
    "batch_page",
    "bulk_detail",
    "bulk_list",
    "chemical_detail",
    "chemical_list",
    "chemical_lot_detail",
    "intermediate_detail",
    "intermediate_list",
    "intermediate_lot_detail",
    "item_consumption",
    "item_correct",
    "item_detail",
    "item_edit",
    "item_fill",
    "item_list",
    "item_new",
    "item_page",
    "movement_reverse",
    "note_collect",
    "note_detail",
    "note_edit",
    "note_list",
    "note_new",
    "note_page",
    "note_reverse",
    "open_list",
    "open_new",
    "vessel_correct",
    "vessel_detail",
    "vessel_edit",
    "vessel_list",
    "vessel_movement_reverse",
    "vessel_new",
    "vessel_page",
    "vessel_transfer",
    "vessel_withdraw",
]
