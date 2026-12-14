"""The demo data set: the records of an invented lab, as the list of
changes that made them, dated back from the day it is seeded as of.

``changes`` is a pure function of that day and a language. Each change
is a frozen dataclass holding its MOMENT, an aware datetime in
``Europe/Berlin``, and the user name of the account that makes it;
every other date a change holds is one the record it makes names.
``demo.seed`` makes the changes, in order, through the application's
own write paths.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from zoneinfo import ZoneInfo

from demo import registry
from demo.registry import DemoSubstance

BERLIN = ZoneInfo("Europe/Berlin")
PASSWORD = "demo"
# The inventory opens this many days before the seeding day.
OPENING_DAYS = 400
# Paper records of the time before are entered within this many days of
# the opening.
ENTRY_DAYS = 30
# Changes of a day lie from 08:00 to before 18:00.
DAY_START = time(8)
DAY_SECONDS = 10 * 60 * 60

type Text = tuple[str, str]


@dataclass(frozen=True)
class Account:
    """A demo account; SIGNS_IN tells whether it has the password
    ``PASSWORD`` and an email address, or no usable password and no
    address."""

    username: str
    first_name: str
    last_name: str
    initials: str
    superuser: bool = False
    signs_in: bool = True

    @property
    def name(self) -> str:
        """The first and last name."""
        return f"{self.first_name} {self.last_name}"

    @property
    def email(self) -> str:
        """``<user name>@example.org`` for an account that signs in,
        or an empty address for a non-signing account."""
        return f"{self.username}@example.org" if self.signs_in else ""


ACCOUNTS = (
    Account("klehmann", "Katrin", "Lehmann", "KL", superuser=True),
    Account("tbauer", "Tobias", "Bauer", "TB"),
    Account("aschmidt", "Anna", "Schmidt", "AS"),
    Account("jkoch", "Jonas", "Koch", "JK"),
    Account("mwolf", "Miriam", "Wolf", "MW", signs_in=False),
)


def signing_in() -> list[Account]:
    """Return the demo accounts that sign in with ``PASSWORD``."""
    return [account for account in ACCOUNTS if account.signs_in]


# ---------------------------------------------------------------------------
# Changes


@dataclass(frozen=True, kw_only=True)
class Change:
    """A change made at MOMENT by the account USER."""

    moment: datetime
    user: str


@dataclass(frozen=True, kw_only=True)
class CreateAccount(Change):
    account: Account


@dataclass(frozen=True, kw_only=True)
class LoadRegistry(Change):
    """Write the demo registry and notebooks."""


@dataclass(frozen=True, kw_only=True)
class CreateCategory(Change):
    """Create the article category KEY with English LABEL and German
    LABEL_DE."""

    key: str
    label: str
    label_de: str


@dataclass(frozen=True, kw_only=True)
class CreateRecipient(Change):
    """Create the recipient KEY with English LABEL and German LABEL_DE."""

    key: str
    label: str
    label_de: str


@dataclass(frozen=True, kw_only=True)
class CreateSupplier(Change):
    """Create the supplier KEY with LABEL and optional German LABEL_DE."""

    key: str
    label: str
    label_de: str = ""


@dataclass(frozen=True, kw_only=True)
class CreatePlace(Change):
    """Create the storage place KEY with English LABEL, German LABEL_DE
    and optional PARENT key."""

    key: str
    label: str
    label_de: str
    parent: str = ""


@dataclass(frozen=True, kw_only=True)
class WriteProcedures(Change):
    """Write the demo procedures and sequences."""


@dataclass(frozen=True, kw_only=True)
class SaveParameters(Change):
    """Store the planning parameters with FIELDS, or change them."""

    fields: dict[str, Any]


@dataclass(frozen=True, kw_only=True)
class OpenItem(Change):
    """Create the item KEY of the substance SUBSTANCE, with
    its opening count, dated the change's day; ARTICLE_NUMBER and
    CATEGORY are its article's, PLACE its storage place's key."""

    key: str
    substance: DemoSubstance
    article_number: str | None
    category: str
    size: Decimal
    unit: str
    quantity: int
    place: str = ""


@dataclass(frozen=True, kw_only=True)
class EnterConsumption(Change):
    item: str
    year: int
    quarter: int
    count: int


@dataclass(frozen=True, kw_only=True)
class BookNote(Change):
    """Book the historical delivery note NUMBER dated DAY.

    LINES gives each item key, batch key and count.
    """

    number: str
    day: date
    recipient: str
    lines: tuple[tuple[str, str, int], ...]


@dataclass(frozen=True, kw_only=True)
class BookDelivery(Change):
    """Deliver COUNT containers of BATCH from ITEM on the change's day.

    The delivery goes to RECIPIENT or is for OWN_USE.
    """

    item: str
    batch: str
    count: int
    recipient: str
    own_use: bool


@dataclass(frozen=True, kw_only=True)
class CollectNote(Change):
    """Collect earlier open deliveries into NUMBER for RECIPIENT."""

    number: str
    recipient: str


@dataclass(frozen=True, kw_only=True)
class ReverseNote(Change):
    """Reverse the historical delivery note NUMBER with NOTE."""

    number: str
    note: str


@dataclass(frozen=True, kw_only=True)
class ReverseDelivery(Change):
    """Reverse the collected delivery of ITEM and BATCH made on DAY."""

    item: str
    batch: str
    day: date
    note: str


@dataclass(frozen=True, kw_only=True)
class RecordBatch(Change):
    """Record the batch KEY of the substance SUBSTANCE, made
    in the lab with the number NUMBER or bought as SOURCE says, with its
    supplier's fields, dated DATE, the day it was made or received, or
    None for a batch known by its number alone.

    The batch's first vessel holds AMOUNT, in UNIT, at LOCATION; an
    AMOUNT of None opens none. RUN, when given, identifies the run by
    order key, stage position and run number: the amount
    is then the batch's yield and waits in its flask when LOCATION is
    empty."""

    key: str
    substance: DemoSubstance
    source: str
    number: str
    supplier: str
    supplier_article_number: str
    supplier_batch: str
    unit: str
    amount: Decimal | None
    location: str
    date: date | None
    run: tuple[str, int, int] | None = None


@dataclass(frozen=True, kw_only=True)
class Withdraw(Change):
    """Take AMOUNT, in the vessel's unit, from the first vessel of the
    batch VESSEL into the first run of stage POSITION of ORDER, dated
    the change's day."""

    vessel: str
    order: str
    position: int
    amount: Decimal


@dataclass(frozen=True, kw_only=True)
class Fill(Change):
    """Fill COUNT containers of ITEM from the first vessel of the batch
    VESSEL, taking AMOUNT in the vessel's unit, dated the change's
    day."""

    item: str
    vessel: str
    count: int
    amount: Decimal


@dataclass(frozen=True, kw_only=True)
class Transfer(Change):
    """Pass AMOUNT, in the unit of the first vessel of the batch VESSEL,
    which is a flask, into a new stored vessel at LOCATION, dated the
    change's day."""

    vessel: str
    amount: Decimal
    location: str


@dataclass(frozen=True, kw_only=True)
class Dispose(Change):
    """Dispose of AMOUNT from the first vessel of batch VESSEL for NOTE."""

    vessel: str
    amount: Decimal
    note: str


@dataclass(frozen=True, kw_only=True)
class SetStatus(Change):
    """Set the state of ITEM to STATUS, as its edit form does."""

    item: str
    status: str


@dataclass(frozen=True, kw_only=True)
class Correct(Change):
    """Set the share of ITEM of the batch BATCH, by its key, or of
    unknown batch when BATCH is None, to COUNT, dated the change's
    day."""

    item: str
    batch: str | None
    count: int
    note: str


@dataclass(frozen=True, kw_only=True)
class CorrectVessel(Change):
    """Set the amount of the first vessel of the batch VESSEL to AMOUNT,
    in its unit, dated the change's day."""

    vessel: str
    amount: Decimal
    note: str


@dataclass(frozen=True, kw_only=True)
class OpenVessel(Change):
    """Record the first vessel of the batch VESSEL, a bought one, as
    opened on the change's day."""

    vessel: str


@dataclass(frozen=True, kw_only=True)
class NameRunEntry(Change):
    """Name ENTRY for run NUMBER of stage POSITION of ORDER.

    The next run is created when it does not yet exist.
    """

    order: str
    position: int
    number: int
    entry: str


@dataclass(frozen=True, kw_only=True)
class FinishRun(Change):
    """Record the outcome of run NUMBER of stage POSITION of ORDER."""

    order: str
    position: int
    number: int
    failed: bool


@dataclass(frozen=True, kw_only=True)
class SaveOrder(Change):
    """Save order KEY with FIELDS and append FREE_STAGES to a new order."""

    key: str
    fields: dict[str, Any]
    free_stages: int = 0


@dataclass(frozen=True, kw_only=True)
class FinishOrderStages(Change):
    """Mark the first COUNT stages of order KEY done."""

    key: str
    count: int


@dataclass(frozen=True, kw_only=True)
class OrderFollowUp(Change):
    """Create or complete an order-level task of TASK_KIND for KEY."""

    key: str
    task_kind: str
    complete: bool


@dataclass(frozen=True, kw_only=True)
class RunningOrderWork(Change):
    """Add analytics to the last stage's run and filling to that stage."""

    key: str


# ---------------------------------------------------------------------------
# The lab


@dataclass(frozen=True)
class _Size:
    """A container size of an article.

    FINAL is the containers it holds on the seeding day. Demand events come
    every GAP days, the first PHASE days after the first day of the
    history, with the counts SIZES in turn; GAP None gives none. OPENED
    is the day of its opening count, in days after the opening. RATE,
    when given, is the containers a quarter its entered consumption
    holds instead of its demand-event rate, entered for the quarters ENTERED
    counts back from the opening's quarter. A size not FILLED gets its
    containers from its opening count alone. STATUS is set on the day
    SET_ASIDE, in days after the opening.
    """

    size: str
    unit: str
    final: int
    gap: int | None = None
    sizes: tuple[int, ...] = ()
    phase: int = 0
    opened: int = 0
    rate: float | None = None
    entered: tuple[int, ...] = (8, 7, 6, 5, 4, 3, 2)
    filled: bool = True
    status: str = "active"
    set_aside: int = 0

    @property
    def per_quarter(self) -> float:
        """The containers its demand events take in a quarter, or its RATE."""
        if self.rate is not None:
            return self.rate
        if not self.gap:
            return 0
        return 91.3125 * sum(self.sizes) / len(self.sizes) / self.gap


@dataclass(frozen=True)
class _RunBatch:
    """A batch of SUBSTANCE from run RUN of stage POSITION on day MADE.

    The yield is AMOUNT in UNIT, kept in a flask unless STORED. DISCARD
    empties the flask that day. WITHDRAWALS give day, destination stage
    and amount in UNIT. SUFFIX ends the batch number.
    """

    substance: DemoSubstance
    unit: str
    amount: str
    position: int
    made: int
    withdrawals: tuple[tuple[int, int, str], ...] = ()
    stored: bool = False
    suffix: str = ""
    run: int = 1
    discard: bool = False


@dataclass(frozen=True)
class _RunEntry:
    """The journal entry and outcome of a demo run on a given day."""

    day: int
    stage: int
    entry: str
    number: int = 1
    failed: bool = False


@dataclass(frozen=True)
class _Synthesis:
    """An order of a substance, its days counted from the opening.

    A synthesis follows the sequence SEQUENCE, by its key, or none when
    it is empty, from its step START_STEP on. STAGE_COUNT gives the
    number of stages from there, and STAGES_DONE gives the days on which
    a number of them is done. RUN_BATCHES give the yields, and JOURNAL
    gives each worked run's entry and outcome. A synthesis that ends
    records its product batch from the run of its last stage on the
    day RECORDED, the day it ends by default. Its yield
    fills its article's items on the days FILLS, keeps REST, in the
    vessel's unit, and, with MOVED, a day and an amount, passes that
    amount on that day from the flask into a stored vessel. The batch
    waits in its flask when FLASK and is stored at LOCATION otherwise.
    A flask's REST is disposed of before its order ends. A synthesis that
    FAILED ends that day as failed, with no batch.
    PLANNED_START is the date recorded as the order's planned start.
    PRIORITY is an entered priority, or None for automatic priority.
    """

    by: str
    created: int
    assignee: str | None = None
    started: int | None = None
    planned_start: int | None = None
    ended: int | None = None
    report: int | None = None
    qc: int | None = None
    cancelled: int | None = None
    failed: int | None = None
    sequence: str = ""
    start_step: int = 1
    stage_count: int = 0
    stages_done: tuple[tuple[int, int], ...] = ()
    run_batches: tuple[_RunBatch, ...] = ()
    journal: tuple[_RunEntry, ...] = ()
    fills: tuple[int, ...] = ()
    rest: str = "0"
    recorded: int | None = None
    flask: bool = False
    moved: tuple[int, str] | None = None
    location: str = "chemicals-cabinet-3"
    priority: str | None = None
    note: Text = ("", "")


@dataclass(frozen=True)
class _Article:
    # The article number, or for an article never delivered, which has
    # none, the name of its substance. NUMBERED tells which.
    number: str
    substance: DemoSubstance
    category: str
    vessel_unit: str
    sizes: tuple[_Size, ...]
    syntheses: tuple[_Synthesis, ...] = ()
    # The molar mass in g/mol the fillings convert with, where the
    # vessel's unit and the items' differ in kind.
    mass: str | None = None
    numbered: bool = True

    @property
    def article_number(self) -> str | None:
        """The article number its items carry, or None."""
        return self.number if self.numbered else None


FRIDGE = "fridge-2-shelf-1"
DESICCATOR = "desiccator-1"

PLACES: tuple[tuple[str, str, str, str], ...] = (
    ("product-cabinet", "Product cabinet", "Produktschrank", ""),
    ("product-cabinet-1", "Compartment 1", "Fach 1", "product-cabinet"),
    ("product-cabinet-2", "Compartment 2", "Fach 2", "product-cabinet"),
    ("product-cabinet-3", "Compartment 3", "Fach 3", "product-cabinet"),
    ("product-cabinet-4", "Compartment 4", "Fach 4", "product-cabinet"),
    ("product-cabinet-5", "Compartment 5", "Fach 5", "product-cabinet"),
    ("acid-cabinet", "Acid cabinet", "Säureschrank", ""),
    ("base-cabinet", "Base cabinet", "Laugenschrank", ""),
    ("chemicals-cabinet-1", "Chemicals cabinet 1", "Chemikalienschrank 1", ""),
    ("chemicals-cabinet-2", "Chemicals cabinet 2", "Chemikalienschrank 2", ""),
    ("chemicals-cabinet-3", "Chemicals cabinet 3", "Chemikalienschrank 3", ""),
    ("desiccator-1", "Desiccator 1", "Exsikkator 1", ""),
    ("desiccator-2", "Desiccator 2", "Exsikkator 2", ""),
    ("fridge-1", "Fridge 1", "Kühlschrank 1", ""),
    ("fridge-2", "Fridge 2", "Kühlschrank 2", ""),
    ("fridge-2-shelf-1", "Shelf 1", "Fach 1", "fridge-2"),
    ("fridge-2-shelf-2", "Shelf 2", "Fach 2", "fridge-2"),
    ("oxidiser-cabinet", "Oxidiser cabinet", "Oxidationsmittelschrank", ""),
    ("safety-cabinet-toxic", "Safety cabinet (toxic)",
     "Sicherheitsschrank (Gift)", ""),
    ("solvent-cabinet", "Solvent cabinet", "Lösungsmittelschrank", ""),
    ("solvent-cabinet-lab-2", "Solvent cabinet (lab 2)",
     "Lösungsmittelschrank (Labor 2)", ""),
)

CATEGORIES: tuple[tuple[str, str, str], ...] = (
    ("alcohols", "Alcohols", "Alkohole"),
    ("amides", "Amides", "Amide"),
    ("anhydrides", "Anhydrides", "Anhydride"),
    ("carboxylic-acids", "Carboxylic acids", "Carbonsäuren"),
    ("esters", "Esters", "Ester"),
    ("ethers", "Ethers", "Ether"),
    ("heterocycles", "Heterocycles", "Heterocyclen"),
    ("hydrocarbons", "Hydrocarbons", "Kohlenwasserstoffe"),
    ("ketones", "Ketones", "Ketone"),
    ("new-compounds", "New compounds", "Neuverbindungen"),
)

ARTICLES = (
    _Article(
        "CH-0012", registry.CINNAMIC_ACID,
        "carboxylic-acids", "mg",
        (_Size("100", "mg", final=4, gap=21, sizes=(2, 3, 2, 4), phase=3),
         _Size("500", "mg", final=3, gap=30, sizes=(1, 2, 1), phase=11),
         _Size("1", "g", final=2, filled=False, status="discontinued",
               set_aside=120)),
        (_Synthesis("mwolf", 0, "mwolf", started=-20, ended=14,
                    report=20, qc=30, fills=(15, 60, 100)),
         _Synthesis("tbauer", 115, "tbauer", started=120,
                    ended=161, report=168, qc=175, fills=(162, 210, 250),
                    note=("Umkristallisiert aus Ethanol/Wasser.",
                          "Recrystallised from ethanol/water.")),
         _Synthesis("aschmidt", 200, cancelled=206,
                    note=("Ausgangsmaterial verunreinigt, neu bestellt.",
                          "Starting material impure; reordered.")),
         _Synthesis("klehmann", 255, "aschmidt", started=260,
                    ended=298, report=305, fills=(299, 330)),
         _Synthesis("klehmann", 330, "tbauer", started=338,
                    priority="high"))),
    _Article(
        "CH-0010", registry.ACETYLSALICYLIC_ACID,
        "carboxylic-acids", "g",
        (_Size("1", "g", final=18, gap=14, sizes=(1, 1, 2), phase=5),
         _Size("5", "g", final=8, gap=33, sizes=(1, 2, 1, 1), phase=17),
         _Size("25", "g", final=1, filled=False, status="not_needed",
               set_aside=200)),
        (_Synthesis("klehmann", 35, "jkoch", started=40,
                    ended=66, report=70, qc=74, sequence="SEQ-0001",
                    stage_count=2, stages_done=((52, 1),),
                    journal=(_RunEntry(50, 1, "CE-3/10"),),
                    run_batches=(_RunBatch(
                        registry.SALICYLIC_ACID, "g", "5", 1, 50,
                        ((53, 2, "5"),)),),
                    fills=(67, 120, 180), location=DESICCATOR),
         _Synthesis("klehmann", 225, "jkoch", started=230,
                    ended=261, report=266, qc=270, sequence="SEQ-0001",
                    stage_count=2, stages_done=((245, 1),),
                    journal=(_RunEntry(245, 1, "CE-3/20"),),
                    run_batches=(_RunBatch(
                        registry.SALICYLIC_ACID, "g", "5", 1, 245,
                        stored=True),),
                    fills=(262, 310, 350), location=DESICCATOR),
         _Synthesis("aschmidt", 380, "aschmidt", planned_start=405,
                    sequence="SEQ-0001", start_step=2, stage_count=1,
                    note=("Ölbad vorher prüfen.",
                          "Check the oil bath first.")))),
    _Article(
        "CH-0013", registry.DIBENZYLIDENEACETONE,
        "ketones", "mg",
        (_Size("250", "mg", final=0, gap=25, sizes=(1, 2, 1, 1),
               phase=8),
         _Size("1", "g", final=4, gap=15, sizes=(1,), opened=340,
               filled=False)),
        (_Synthesis("tbauer", 85, "tbauer", started=90,
                    ended=115, report=118, qc=122, fills=(116, 180)),
         _Synthesis("tbauer", 245, "jkoch", started=250,
                    ended=270, report=274, qc=280, fills=(271, 300)),
         _Synthesis("jkoch", 310, "jkoch", started=315, failed=327,
                    note=("Produkt zersetzt sich bei der Aufarbeitung.",
                          "The product decomposed during the work-up."))
         )),
    _Article(
        "CH-0016", registry.ISOPENTYL_ACETATE,
        "esters", "g",
        (_Size("1", "g", final=3, gap=10, sizes=(1, 2, 1), phase=2),
         _Size("5", "g", final=5, gap=30, sizes=(1, 1, 2), phase=9),
         _Size("10", "g", final=3, gap=35, sizes=(1, 1), phase=20)),
        (_Synthesis("klehmann", 25, "tbauer", started=30,
                    ended=58, report=63, qc=66, fills=(59, 110, 150),
                    location=FRIDGE),
         _Synthesis("tbauer", 195, "jkoch", started=200,
                    ended=225, report=230, qc=233, fills=(226, 280, 330),
                    location=FRIDGE),
         _Synthesis("klehmann", 335, "tbauer", started=340,
                    ended=360, report=365, fills=(361,), rest="200",
                    location=FRIDGE))),
    _Article(
        "CH-0001", registry.SUBSTANCE_1_4_BROMOPHENYL_ETHANOL,
        "alcohols", "mg",
        (_Size("50", "mg", final=6, gap=200, sizes=(3,), phase=60),
         _Size("250", "mg", final=3, rate=2, entered=(8, 7, 6, 5),
               filled=False)),
        (_Synthesis("klehmann", 385, "jkoch", planned_start=410,
                    priority="low"),)),
    _Article(
        "CH-0002", registry.SUBSTANCE_1_BIPHENYL_4_YL_ETHANOL,
        "alcohols", "mg",
        (_Size("10", "umol", final=10, gap=30, sizes=(2, 3), phase=4),
         _Size("50", "umol", final=5, gap=35, sizes=(1, 1, 2), phase=15)),
        (_Synthesis("klehmann", 75, "jkoch", started=80,
                    ended=110, report=115, qc=121, sequence="SEQ-0002",
                    stage_count=2, stages_done=((95, 1),),
                    journal=(_RunEntry(93, 1, "CE-3/12"),),
                    run_batches=(_RunBatch(
                        registry.SUBSTANCE_4_ACETYLBIPHENYL, "g", "3", 1, 93,
                        ((96, 2, "3"),)),),
                    fills=(111, 200, 300), rest="150"),
         _Synthesis("klehmann", 380, "jkoch", started=388,
                    sequence="SEQ-0002", stage_count=2,
                    stages_done=((396, 1),),
                    journal=(_RunEntry(390, 1, "CE-3/3", failed=True),
                             _RunEntry(396, 1, "CE-3/2", number=2)),
                    run_batches=(
                        _RunBatch(registry.SUBSTANCE_4_ACETYLBIPHENYL,
                                  "g", "0.05", 1, 390, discard=True),
                        _RunBatch(registry.SUBSTANCE_4_ACETYLBIPHENYL,
                                  "g", "3", 1, 396, ((398, 2, "2"),),
                                  suffix="FA", run=2),
                        _RunBatch(registry.SUBSTANCE_4_ACETYLBIPHENYL,
                                  "g", "1.5", 1, 396, stored=True,
                                  suffix="FB", run=2)))),
        mass="198.26"),
    _Article(
        registry.SUBSTANCE_1_PHENYLETHANOL.name,
        registry.SUBSTANCE_1_PHENYLETHANOL,
        "alcohols", "mg",
        (_Size("100", "mg", final=8, opened=310),),
        (_Synthesis("aschmidt", 280, "aschmidt",
                    started=285, ended=312, report=314, qc=315,
                    fills=(311,), rest="150", recorded=305, flask=True,
                    moved=(311, "200")),),
        numbered=False),
    _Article(
        "NV-0007", registry.NEW_COMPOUND_7,
        "new-compounds", "umol",
        (_Size("10", "mg", final=4, gap=20, sizes=(1, 2), phase=6),),
        (_Synthesis("tbauer", 95, "aschmidt", started=100,
                    ended=140, report=146, qc=150, fills=(141, 250, 330),
                    rest="600", location=FRIDGE),
         _Synthesis("aschmidt", 365, "aschmidt", started=372,
                    note=("Ansatz verdoppelt.", "Scale doubled."))),
        mass="250"),
)


ARTICLES += (
    _Article(
        "CH-0021", registry.BENZILIC_ACID,
        "carboxylic-acids", "g",
        (_Size("250", "mg", final=3, rate=1, filled=False),
         _Size("1", "g", final=1, rate=1, filled=False)),
        (_Synthesis("jkoch", 230, "jkoch", started=235,
                    ended=250, report=253, qc=255,
                    rest="8", location=DESICCATOR),),
    ),
    _Article(
        "CH-0022", registry.HEXAPHENYLBENZENE,
        "hydrocarbons", "g",
        (_Size("250", "mg", final=4, rate=2, filled=False),
         _Size("1", "g", final=2, rate=1, filled=False)),
        (_Synthesis("jkoch", 370, "jkoch", started=375,
                    sequence="SEQ-0004",
                    stage_count=4,
                    stages_done=((384, 1), (392, 2)),
                    journal=(_RunEntry(379, 1, "CE-3/39", failed=True),
                             _RunEntry(384, 1, "CE-3/40", number=2),
                             _RunEntry(392, 2, "CE-3/41")),
                    run_batches=(
                        _RunBatch(registry.BENZOIN, "g", "0.1", 1, 379,
                                  discard=True),
                        _RunBatch(registry.BENZOIN, "g", "8", 1, 384,
                                  stored=True, run=2),
                        _RunBatch(registry.BENZIL, "g", "6", 2, 392,
                                  stored=True)), location=DESICCATOR),),
    ),
    _Article(
        "CH-0023", registry.BIPHENYL_4_YLMETHANOL,
        "alcohols", "g",
        (_Size("250", "mg", final=5, rate=3, filled=False),
         _Size("1", "g", final=3, rate=1, filled=False)),
        (_Synthesis("jkoch", 232, "jkoch", started=237,
                    ended=252, report=255, qc=257,
                    rest="10", location=DESICCATOR),),
    ),
    _Article(
        "CH-0024", registry.N_BENZYLBIPHENYL_4_CARBOXAMIDE,
        "amides", "g",
        (_Size("250", "mg", final=6, rate=1, filled=False),
         _Size("1", "g", final=4, rate=1, filled=False)),
    ),
    _Article(
        "CH-0025", registry.SUBSTANCE_4_METHOXYCINNAMIC_ACID,
        "carboxylic-acids", "g",
        (_Size("250", "mg", final=7, rate=2, filled=False),
         _Size("1", "g", final=1, rate=1, filled=False)),
        (_Synthesis("jkoch", 234, "jkoch", started=239,
                    ended=254, report=257, qc=259,
                    rest="12", location=DESICCATOR),),
    ),
    _Article(
        "CH-0026", registry.ETHANOANTHRACENE_DICARBOXYLIC_ANHYDRIDE,
        "anhydrides", "g",
        (_Size("250", "mg", final=3, rate=3, filled=False),
         _Size("1", "g", final=2, rate=1, filled=False)),
    ),
    _Article(
        "CH-0027", registry.SUBSTANCE_2_BUTOXYNAPHTHALENE,
        "ethers", "g",
        (_Size("250", "mg", final=4, rate=1, filled=False),
         _Size("1", "g", final=3, rate=1, filled=False)),
    ),
    _Article(
        "CH-0028", registry.ISOBORNEOL,
        "alcohols", "g",
        (_Size("250", "mg", final=5, rate=2, filled=False),
         _Size("1", "g", final=4, rate=1, filled=False)),
    ),
    _Article(
        "CH-0029", registry.TRIPHENYLMETHANOL,
        "alcohols", "g",
        (_Size("250", "mg", final=6, rate=3, filled=False),
         _Size("1", "g", final=1, rate=1, filled=False)),
        (_Synthesis("jkoch", 238, "jkoch", started=243,
                    ended=258, report=261, qc=263,
                    rest="16", location=DESICCATOR),),
    ),
    _Article(
        "CH-0030", registry.SUBSTANCE_4_BROMOACETANILIDE,
        "amides", "g",
        (_Size("250", "mg", final=7, rate=1, filled=False),
         _Size("1", "g", final=2, rate=1, filled=False)),
    ),
    _Article(
        "CH-0031", registry.CHALCONE,
        "ketones", "g",
        (_Size("250", "mg", final=3, rate=2, filled=False),
         _Size("1", "g", final=3, rate=1, filled=False)),
    ),
    _Article(
        "CH-0032", registry.SUBSTANCE_2_5_DIMETHYL_1_PHENYLPYRROLE,
        "heterocycles", "g",
        (_Size("250", "mg", final=4, rate=3, filled=False),
         _Size("1", "g", final=4, rate=1, filled=False)),
    ),
    _Article(
        "CH-0033", registry.ETHYL_TETRAHYDROPYRIMIDINONE_CARBOXYLATE,
        "heterocycles", "g",
        (_Size("250", "mg", final=5, rate=1, filled=False),
         _Size("1", "g", final=1, rate=1, filled=False)),
    ),
)


@dataclass(frozen=True)
class _Intermediate:
    """A substance without an article that a synthesis
    yields a batch of, recorded from its run the day it ends, yielding
    AMOUNT in UNIT. With a SUPPLIER, a batch bought from it, with its
    ARTICLE and BATCH numbers, is received that day beside the batch
    made in the lab, which then yields MADE in UNIT, and the bought one
    AMOUNT."""

    substance: DemoSubstance
    unit: str
    amount: str
    synthesis: _Synthesis
    supplier: str = ""
    article: str = ""
    batch: str = ""
    made: str = ""


INTERMEDIATES = (
    _Intermediate(
        registry.SUBSTANCE_4_ACETYLBIPHENYL, "g", "12",
        _Synthesis("klehmann", 145, "jkoch", started=150, ended=168,
                   report=171, qc=173,
                   note=("Vorstufe für CH-0002.",
                         "Precursor of CH-0002."))),
    _Intermediate(
        registry.ETHYL_CINNAMATE, "g", "25",
        _Synthesis("klehmann", 205, "klehmann", started=210, ended=236,
                   report=238, qc=239,
                   note=("Auftragssynthese; die Charge ist die des "
                         "Lieferanten.",
                         "Contract synthesis; the batch is the "
                         "supplier's.")),
        supplier="ChemPur GmbH", article="CP-4471", batch="CP240917",
        made="2"),
)


@dataclass(frozen=True)
class _Loose:
    """A batch of the substance SUBSTANCE, made in the lab
    before the application and recorded without a run on the day
    ENTERED, in days after the opening, by BY: it was MADE that many
    days after the opening, a negative number of days before it, and its
    stored vessel holds AMOUNT in UNIT at LOCATION."""

    substance: DemoSubstance
    unit: str
    amount: str
    made: int
    entered: int
    by: str
    location: str


LOOSE = (
    _Loose(registry.ETHYL_CINNAMATE, "g", "8", -150, 3, "mwolf",
           "fridge-2-shelf-2"),
    _Loose(registry.METHYL_SALICYLATE, "g", "12", -220, 5, "tbauer",
           DESICCATOR),
    _Loose(registry.TETRAPHENYLCYCLOPENTADIENONE, "g", "8", -100, 7, "jkoch",
           DESICCATOR),
    _Loose(registry.BIPHENYL_4_CARBOXYLIC_ACID, "g", "10", -109, 8, "jkoch",
           DESICCATOR),
    _Loose(registry.METHYL_BIPHENYL_4_CARBOXYLATE, "g", "12", -118, 9, "jkoch",
           DESICCATOR),
    _Loose(registry.CAMPHOR, "g", "14", -127, 10, "jkoch",
           DESICCATOR),
    _Loose(registry.ACETANILIDE, "g", "16", -136, 11, "jkoch",
           DESICCATOR),
    _Loose(registry.METHYL_BENZOATE, "g", "18", -145, 12, "jkoch",
           DESICCATOR),
)

# Bought stock: substance, supplier, catalogue number, supplier batch,
# opening mass and storage place key.
COMMERCIAL = (
    (registry.ETHANOL, "Carl Roth", "9065", "L260301", "1970",
     "solvent-cabinet"),
    (registry.ETHYL_ACETATE, "Merck", "100868", "L260302", "2250",
     "solvent-cabinet"),
    (registry.SODIUM_HYDROXIDE, "Sigma-Aldrich", "71690", "L260303", "500",
     "base-cabinet"),
    (registry.SUBSTANCE_1_3_DIPHENYLACETONE, "Sigma-Aldrich", "D204609",
     "L260100", "100", "chemicals-cabinet-1"),
    (registry.SUBSTANCE_1_BROMOBUTANE, "TCI", "B0597", "L260101", "250",
     "solvent-cabinet"),
    (registry.SUBSTANCE_2_NAPHTHOL, "abcr", "AB117486", "L260102", "500",
     "chemicals-cabinet-3"),
    (registry.SUBSTANCE_2_PROPANOL, "Merck", "101207", "L260103", "1965",
     "solvent-cabinet"),
    (registry.SUBSTANCE_4_BROMOACETOPHENONE, "Carl Roth", "9141.5",
     "L260104", "100", "chemicals-cabinet-2"),
    (registry.SUBSTANCE_4_METHYLBENZALDEHYDE, "Fluorochem", "F003003",
     "L260105", "250", "chemicals-cabinet-3"),
    (registry.SUBSTANCE_4_METHYLBENZOIC_ACID, "VWR", "20923.336", "L260106",
     "500", "acid-cabinet"),
    (registry.ACETIC_ACID, "Alfa Aesar", "A10854", "L260107", "500",
     "acid-cabinet"),
    (registry.ACETIC_ANHYDRIDE, "Sigma-Aldrich", "D207145", "L260108", "100",
     "solvent-cabinet"),
    (registry.ACETONE, "TCI", "B0893", "L260109", "1975", "solvent-cabinet"),
    (registry.ACETOPHENONE, "abcr", "AB118870", "L260110", "500",
     "chemicals-cabinet-2"),
    (registry.ACTIVATED_CARBON, "Merck", "102111", "L260111", "1000",
     "chemicals-cabinet-3"),
    (registry.ADIPIC_ACID, "Carl Roth", "9293.5", "L260112", "100",
     "acid-cabinet"),
    (registry.AMMONIUM_NITRATE, "Fluorochem", "F004099", "L260113", "250",
     "oxidiser-cabinet"),
    (registry.ANILINE, "VWR", "21059.344", "L260114", "250",
     "safety-cabinet-toxic"),
    (registry.ANISALDEHYDE, "Alfa Aesar", "A11278", "L260115", "1000",
     "chemicals-cabinet-1"),
    (registry.ANTHRACENE, "Sigma-Aldrich", "D209681", "L260116", "100",
     "chemicals-cabinet-2"),
    (registry.BENZALDEHYDE, "TCI", "B1189", "L260117", "100", "fridge-1"),
    (registry.BENZOIC_ACID, "abcr", "AB120254", "L260118", "500",
     "acid-cabinet"),
    (registry.BENZOPHENONE, "Merck", "103015", "L260119", "1000",
     "safety-cabinet-toxic"),
    (registry.BENZYLAMINE, "Carl Roth", "9445.5", "L260120", "100",
     "chemicals-cabinet-3"),
    (registry.BORIC_ACID, "Fluorochem", "F005195", "L260121", "250",
     "acid-cabinet"),
    (registry.BORNEOL, "VWR", "21195.352", "L260122", "500",
     "chemicals-cabinet-2"),
    (registry.BROMOBENZENE, "Alfa Aesar", "A11702", "L260123", "250",
     "safety-cabinet-toxic"),
    (registry.CELITE, "Sigma-Aldrich", "D212217", "L260124", "100",
     "chemicals-cabinet-1"),
    (registry.COPPER_II_ACETATE, "TCI", "B1485", "L260125", "250",
     "chemicals-cabinet-2"),
    (registry.CYCLOHEXANONE, "abcr", "AB121638", "L260126", "500",
     "solvent-cabinet"),
    (registry.DIETHYL_ETHER, "Merck", "103919", "L260127", "1780",
     "solvent-cabinet"),
    (registry.DIMETHYL_SULFOXIDE, "Carl Roth", "9597.5", "L260128", "100",
     "chemicals-cabinet-2"),
    (registry.DIPHENYL_ETHER, "Fluorochem", "F006291", "L260129", "250",
     "chemicals-cabinet-3"),
    (registry.DIPHENYLACETYLENE, "VWR", "21331.360", "L260130", "500",
     "chemicals-cabinet-1"),
    (registry.ETHYL_ACETOACETATE, "Alfa Aesar", "A12126", "L260131", "1000",
     "chemicals-cabinet-2"),
    (registry.ETHYL_LACTATE, "Sigma-Aldrich", "D214753", "L260132", "100",
     "chemicals-cabinet-3"),
    (registry.ETHYL_TRIPHENYLPHOSPHORANYLIDENE_ACETATE, "TCI", "B1781",
     "L260133", "250", "chemicals-cabinet-1"),
    (registry.ETHYLBENZENE, "abcr", "AB123022", "L260134", "2165",
     "solvent-cabinet"),
    (registry.HEPTANE, "Merck", "104823", "L260135", "1710",
     "solvent-cabinet"),
    (registry.HEXANE, "Carl Roth", "9749.5", "L260136", "1650",
     "solvent-cabinet"),
    (registry.HEXANE_2_5_DIONE, "Fluorochem", "F007387", "L260137", "250",
     "chemicals-cabinet-2"),
    (registry.HYDROGEN_CHLORIDE, "VWR", "21467.368", "L260138", "500",
     "acid-cabinet"),
    (registry.IODINE, "Alfa Aesar", "A12550", "L260139", "1000",
     "chemicals-cabinet-1"),
    (registry.IRON_III_CHLORIDE, "Sigma-Aldrich", "D217289", "L260140", "100",
     "chemicals-cabinet-2"),
    (registry.ISOPENTYL_ALCOHOL, "TCI", "B2077", "L260141", "250",
     "solvent-cabinet"),
    (registry.LITHIUM_CHLORIDE, "abcr", "AB124406", "L260142", "250",
     "desiccator-1"),
    (registry.MAGNESIUM, "Merck", "105727", "L260143", "250", "desiccator-2"),
    (registry.MALEIC_ANHYDRIDE, "Carl Roth", "9901.5", "L260144", "250",
     "desiccator-2"),
    (registry.MALONIC_ACID, "Fluorochem", "F008483", "L260145", "250",
     "acid-cabinet"),
    (registry.METHANOL, "VWR", "21603.376", "L260146", "1980",
     "solvent-cabinet"),
    (registry.METHYL_SALICYLATE, "Alfa Aesar", "A12974", "L260147", "1000",
     "chemicals-cabinet-3"),
    (registry.PALLADIUM_ACETATE, "Sigma-Aldrich", "D219825", "L260148", "100",
     "fridge-1"),
    (registry.PETROLEUM_ETHER, "TCI", "B2373", "L260149", "1600",
     "solvent-cabinet"),
    (registry.PHENETHYL_ALCOHOL, "abcr", "AB125790", "L260150", "500",
     "chemicals-cabinet-3"),
    (registry.PHENYLBORONIC_ACID, "Merck", "106631", "L260151", "1000",
     "chemicals-cabinet-1"),
    (registry.PHOSPHORIC_ACID, "Carl Roth", "10053.5", "L260152", "500",
     "acid-cabinet"),
    (registry.PIPERIDINE, "Fluorochem", "F009579", "L260153", "250",
     "safety-cabinet-toxic"),
    (registry.POTASSIUM_CARBONATE, "VWR", "21739.334", "L260154", "500",
     "chemicals-cabinet-1"),
    (registry.POTASSIUM_HYDROXIDE, "Alfa Aesar", "A13398", "L260155", "500",
     "base-cabinet"),
    (registry.PYRIDINE, "Sigma-Aldrich", "D222361", "L260156", "250",
     "safety-cabinet-toxic"),
    (registry.SODIUM_ACETATE, "TCI", "B2669", "L260157", "250",
     "chemicals-cabinet-1"),
    (registry.SODIUM_BOROHYDRIDE, "abcr", "AB127174", "L260158", "100",
     "desiccator-1"),
    (registry.SODIUM_BROMIDE, "Merck", "107535", "L260159", "1000",
     "chemicals-cabinet-3"),
    (registry.SODIUM_CHLORIDE, "Carl Roth", "10205.5", "L260160", "100",
     "chemicals-cabinet-1"),
    (registry.SODIUM_HYDROGEN_CARBONATE, "Fluorochem", "F010675", "L260161",
     "250", "chemicals-cabinet-2"),
    (registry.SODIUM_HYDROGEN_SULFITE, "VWR", "21875.342", "L260162", "500",
     "chemicals-cabinet-3"),
    (registry.SODIUM_HYPOCHLORITE, "Alfa Aesar", "A13822", "L260163", "500",
     "base-cabinet"),
    (registry.SODIUM_SULFATE, "Sigma-Aldrich", "D224897", "L260164", "100",
     "chemicals-cabinet-2"),
    (registry.SUCCINIC_ACID, "TCI", "B2965", "L260165", "250", "acid-cabinet"),
    (registry.SULFURIC_ACID, "abcr", "AB128558", "L260166", "500",
     "acid-cabinet"),
    (registry.TETRABUTYLAMMONIUM_BROMIDE, "Merck", "108439", "L260167", "1000",
     "chemicals-cabinet-2"),
    (registry.TETRAHYDROFURAN, "Carl Roth", "10357.5", "L260168", "2220",
     "solvent-cabinet"),
    (registry.THIAMINE_HYDROCHLORIDE, "Fluorochem", "F011771", "L260169",
     "250", "chemicals-cabinet-1"),
    (registry.TOLUENE, "VWR", "22011.350", "L260170", "2170",
     "solvent-cabinet"),
    (registry.UREA, "Alfa Aesar", "A14246", "L260171", "1000",
     "chemicals-cabinet-3"),
    (registry.VANILLIN, "Sigma-Aldrich", "D227433", "L260172", "100",
     "chemicals-cabinet-1"),
    (registry.XYLENE, "TCI", "B3261", "L260173", "2150", "solvent-cabinet"),
    (registry.SILICA, "Merck", "107734", "TA2214034", "1000",
     "chemicals-cabinet-3"),
)

# Where the second bottle of a chemical stands, apart from the first.
SECOND_PLACES: dict[DemoSubstance, str] = {
    registry.BENZALDEHYDE: "fridge-2",
    registry.METHANOL: "solvent-cabinet-lab-2",
    registry.ACETONE: "solvent-cabinet-lab-2",
    registry.VANILLIN: "chemicals-cabinet-3",
}

RECIPIENTS: tuple[tuple[str, str, str], ...] = (
    ("weber-group", "Weber group (biochemistry)", "AG Weber (Biochemie)"),
    ("analytical-lab", "Analytical laboratory", "Analytiklabor"),
    ("pharmacology", "Pharmacology", "Pharmakologie"),
    ("formulation", "Formulation", "Formulierung"),
)
SUPPLIERS: tuple[tuple[str, str], ...] = (
    ("abcr", "abcr"),
    ("alfa-aesar", "Alfa Aesar"),
    ("carl-roth", "Carl Roth"),
    ("chempur", "ChemPur GmbH"),
    ("fluorochem", "Fluorochem"),
    ("merck", "Merck"),
    ("sigma-aldrich", "Sigma-Aldrich"),
    ("tci", "TCI"),
    ("vwr", "VWR"),
)
SUPPLIER_KEYS = {label: key for key, label in SUPPLIERS}
# The staff who book the daily work, and those who did in the first
# weeks.
STAFF = ("tbauer", "aschmidt", "jkoch")
FIRST_WEEKS = ("mwolf", "tbauer")
# The variation of entered quarters around a size's rate.
VARIATION = (0.9, 1.1, 1.0, 0.85, 1.15, 1.0, 1.0)
# The delivery reversed: its article, the position of its size and the
# first eligible event among the size's current demand events. The size
# corrected: its article, its position and the day. The vessel corrected:
# its article, the position of its synthesis, the day and the amount
# found missing. The historical note entered twice, by its position.
REVERSED = ("CH-0016", 0, 14)
CORRECTED = ("CH-0016", 1, 180)
CORRECTED_VESSEL = ("CH-0016", 2, 370, "1.5")
DUPLICATED = 2
# The number of the batch of an article's old stock starts with this
# text, and ends with the article number.
LEGACY_PREFIX = "ALT-"
FACTOR = {"mg": Decimal(1), "g": Decimal(1000), "umol": Decimal(1),
          "mmol": Decimal(1000)}
MASS_UNITS = ("mg", "g")
DEFAULTS = {"certainty": 0.95, "buffer_days": 28,
            "default_synthesis_days": 21, "history_quarters": 12,
            "min_events": 6, "high_days": 14, "medium_days": 56,
            "target_days": 365}

NOTES = {
    "reversed delivery": ("Falscher Empfänger, Gebinde zurückgenommen.",
                          "Wrong recipient; container taken back."),
    "correction": ("Inventur: ein Gebinde fehlt.",
                   "Stocktaking: one container missing."),
    "vessel correction": ("Nachgewogen.", "Weighed again."),
    "duplicate": ("Doppelt erfasst, siehe {number}.",
                  "Entered twice, see {number}."),
}


def size_key(article: str, size: _Size) -> str:
    """The key of an article's item of SIZE."""
    return f"{article}/{size.size}{size.unit}"


# ---------------------------------------------------------------------------
# The timeline


class _Timeline:
    """The changes of the data set as of TODAY in LANGUAGE, collected in
    any order and given their moments by ``changes``."""

    def __init__(self, today: date, language: str) -> None:
        self.today = today
        self.opening = today - timedelta(days=OPENING_DAYS)
        self.language = language
        self.pending: list[tuple[date, int, int, type, dict[str, Any]]] = []

    def day(self, offset: int) -> date:
        """The day OFFSET days after the opening."""
        return self.opening + timedelta(days=offset)

    def text(self, pair: Text) -> str:
        """PAIR's German text, or its English one in English."""
        return pair[0] if self.language == "de" else pair[1]

    def add(self, on: date, rank: int, kind: type, **fields: Any) -> None:
        """Make a change of KIND on the day ON; on one day, changes come
        in order of RANK, then in the order they were added."""
        self.pending.append((on, rank, len(self.pending), kind, fields))

    def changes(self) -> list[Change]:
        """Return the changes in order, each day's spread evenly from
        08:00 to before 18:00."""
        ordered = sorted(self.pending, key=lambda entry: entry[:3])
        per_day: dict[date, int] = defaultdict(int)
        for on, *_rest in ordered:
            per_day[on] += 1
        seen: dict[date, int] = defaultdict(int)
        found = []
        for on, _rank, _seq, kind, fields in ordered:
            step = DAY_SECONDS // per_day[on]
            moment = datetime.combine(on, DAY_START, BERLIN) + timedelta(
                seconds=seen[on] * step)
            seen[on] += 1
            found.append(kind(moment=moment, **fields))
        return found


# Ranks of the changes of one day: an order ends after its product batch
# is recorded and its flask emptied.
(ACCOUNT, REGISTRY, PARAMETERS, ITEM, ORDER, BATCH, DISPOSAL, END, FILL,
 WITHDRAWAL, TRANSFER, NOTE, DELIVERY, REVERSAL, CORRECTION, ENTRY,
 HISTORICAL, VESSEL_CORRECTION, STATUS) = range(19)


def staff(offset: int, turn: int = 0) -> str:
    """The account that books the daily work OFFSET days after the
    opening."""
    people = FIRST_WEEKS if offset < ENTRY_DAYS else STAFF
    return people[(offset + turn) % len(people)]


def quarter_of(day: date) -> tuple[int, int]:
    """Return the year and the quarter, 1 to 4, of DAY."""
    return day.year, (day.month - 1) // 3 + 1


def quarter_start(quarter: tuple[int, int]) -> date:
    """Return the first day of QUARTER, a year and a quarter."""
    year, number = quarter
    return date(year, 3 * number - 2, 1)


def back(quarter: tuple[int, int], count: int) -> tuple[int, int]:
    """The quarter COUNT quarters before QUARTER."""
    year, number = quarter
    index = year * 4 + number - 1 - count
    return index // 4, index % 4 + 1


def amount_of(article: _Article, size: _Size, count: int) -> Decimal:
    """The amount COUNT containers of SIZE take from a vessel of ARTICLE,
    in the vessel's unit, rounded half up to three places."""
    base = Decimal(count) * Decimal(size.size) * FACTOR[size.unit]
    if (size.unit in MASS_UNITS) != (article.vessel_unit in MASS_UNITS):
        mass = Decimal(article.mass)
        base = (base * 1000 / mass if size.unit in MASS_UNITS
                else base * mass / 1000)
    return (base / FACTOR[article.vessel_unit]).quantize(
        Decimal("0.001"), ROUND_HALF_UP)


def changes(today: date, language: str) -> list[Change]:
    """Return the changes of the data set as of TODAY, its free texts in
    LANGUAGE, ``de`` or ``en``, in the order they are made.

    The inventory opens ``OPENING_DAYS`` before TODAY; no change lies
    later than TODAY. Raise ValueError when the lab's plan cannot be
    met, such as a size whose stock would fall below zero.
    """
    line = _Timeline(today, language)
    for account in ACCOUNTS:
        line.add(line.opening, ACCOUNT, CreateAccount,
                 user=account.username, account=account)
    line.add(line.opening, REGISTRY, LoadRegistry, user="klehmann")
    for key, label, label_de in CATEGORIES:
        line.add(line.opening, REGISTRY, CreateCategory, user="klehmann",
                 key=key, label=label, label_de=label_de)
    for key, label, label_de in RECIPIENTS:
        line.add(line.opening, REGISTRY, CreateRecipient, user="klehmann",
                 key=key, label=label, label_de=label_de)
    for key, label in SUPPLIERS:
        line.add(line.opening, REGISTRY, CreateSupplier, user="klehmann",
                 key=key, label=label)
    for key, label, label_de, parent in PLACES:
        line.add(line.opening, REGISTRY, CreatePlace, user="klehmann",
                 key=key, label=label, label_de=label_de, parent=parent)
    for position, article in enumerate(ARTICLES):
        compartment = f"product-cabinet-{1 + position % 5}"
        for turn in range(len(article.sizes)):
            box_number = 3 * position + turn + 1
            line.add(line.opening, REGISTRY, CreatePlace, user="klehmann",
                     key=f"box-{box_number}", label=f"Box {box_number}",
                     label_de=f"Box {box_number}", parent=compartment)
    line.add(line.opening, REGISTRY, WriteProcedures, user="klehmann")
    line.add(line.day(1), PARAMETERS, SaveParameters, user="klehmann",
             fields={**DEFAULTS, "target_days": 180})
    line.add(line.day(200), PARAMETERS, SaveParameters, user="klehmann",
             fields={"target_days": 365})
    events = _all_demand_events(line)
    deliveries: list[tuple[date, str, str, int]] = []
    numbers = _numbers(line)
    for article in ARTICLES:
        deliveries += _article(line, article, numbers, events)
    for intermediate in INTERMEDIATES:
        _intermediate(line, intermediate, numbers)
    _loose(line, numbers)
    for substance, article, batch in (
            (registry.ETHANOL, "2509.2500", "CP260101"),
            (registry.ETHYL_ACETATE, "3317.2500", "CP260102"),
            (registry.SODIUM_HYDROXIDE, "6078.0500", "CP260103")):
        line.add(line.day(1), BATCH, RecordBatch, user="mwolf",
                 key=f"purchased/{substance.name}", substance=substance,
                 source="bought",
                 number="", supplier=SUPPLIER_KEYS["ChemPur GmbH"],
                 supplier_article_number=article, supplier_batch=batch,
                 unit="g", amount=Decimal("500"),
                 location=("base-cabinet"
                           if substance is registry.SODIUM_HYDROXIDE
                           else "solvent-cabinet"),
                 date=line.day(1))
    for index, row in enumerate(COMMERCIAL):
        substance, supplier, article, batch, amount, location = row
        vessel = f"commercial/{substance.name}"
        line.add(line.day(2), BATCH, RecordBatch, user="mwolf",
                 key=vessel, substance=substance, source="bought", number="",
                 supplier=SUPPLIER_KEYS[supplier],
                 supplier_article_number=article,
                 supplier_batch=batch, unit="g", amount=Decimal(amount) * (
                     Decimal("0.7") if index % 5 == 0 else Decimal("1")),
                 location=location, date=line.day(2))
        if index % 5 == 0 or substance in SECOND_PLACES:
            line.add(line.day(12 + index), BATCH, OpenVessel,
                     user="tbauer", vessel=vessel)
    for index, substance in enumerate(SECOND_PLACES):
        line.add(line.day(10), BATCH, RecordBatch, user="tbauer",
                 key=f"commercial/{substance.name}/second",
                 substance=substance, source="bought", number="",
                 supplier=SUPPLIER_KEYS["Carl Roth"],
                 supplier_article_number=("4184.1", "4627.1", "9372.1",
                                          "3823.1")[index],
                 supplier_batch=f"R{260200 + index}", unit="g",
                 amount=Decimal("250"),
                 location=SECOND_PLACES[substance],
                 date=line.day(10))
    _notes(line, deliveries)
    return line.changes()


def _initials(user: str) -> str:
    """The initials of the demo account USER, by its user name."""
    return next(account.initials for account in ACCOUNTS
                if account.username == user)


def _last(synthesis: _Synthesis) -> int:
    """The position of the last stage of SYNTHESIS, an order with one
    plain stage when it follows no sequence."""
    return synthesis.stage_count or 1


def _numbers(line: _Timeline) -> dict[tuple[str, Any], str]:
    """The number of each made batch: of each synthesis that ends, by its
    article, or its intermediate's name, and its position; of each batch
    a run makes, by its synthesis's key and its position among the
    run batches; and of each loose batch, by ``loose`` and its
    position.

    A number is the initials of the account that records the batch, the
    year of its day and a serial of three digits, numbered in the order
    of the days the batches are made, then the suffix of a run batch.
    """
    syntheses = [(article.number, position, synthesis)
                 for article in ARTICLES
                 for position, synthesis in enumerate(article.syntheses)]
    syntheses += [(intermediate.substance.name, 0, intermediate.synthesis)
                  for intermediate in INTERMEDIATES]
    made: list[tuple[date, tuple[str, Any], str, str]] = []
    for number, position, synthesis in syntheses:
        if synthesis.ended is not None:
            day = line.day(synthesis.recorded if synthesis.recorded
                           is not None else synthesis.ended)
            made.append((day, (number, position),
                         _initials(synthesis.by), ""))
        made += [(line.day(batch.made), (f"{number}#{position}", index),
                  _initials(synthesis.by), batch.suffix)
                 for index, batch in enumerate(synthesis.run_batches)]
    made += [(line.day(loose.made), ("loose", index), _initials(loose.by),
              "") for index, loose in enumerate(LOOSE)]
    return {key: f"{initials}{day:%y}{serial:03d}{suffix}"
            for serial, (day, key, initials, suffix)
            in enumerate(sorted(made, key=lambda entry: entry[0]), 1)}


def _article(line: _Timeline, article: _Article,
             numbers: dict[tuple[str, Any], str],
             events: dict[str, list[tuple[date, int]]]
             ) -> list[tuple[date, str, str, int]]:
    """Add the changes of ARTICLE but its delivery notes, and return its
    event lines, each a day, an item key, a batch key and a count.

    The article's events from before the opening name its batch of old
    stock, recorded by its number alone on the opening day; the later
    ones name the batches the items' containers are of (``_share_out``).
    """
    yields = set()
    for position, synthesis in enumerate(article.syntheses):
        key = f"{article.number}#{position}"
        _order(line, key, article.substance, synthesis)
        _run_batches(line, key, synthesis, numbers)
        if synthesis.ended is not None:
            yields.add(position)
    opportunities = sorted(
        (offset, position) for position, synthesis
        in enumerate(article.syntheses) if position in yields
        for offset in synthesis.fills)
    taken: dict[int, Decimal] = defaultdict(Decimal)
    found = []
    legacy = f"{article.number}/legacy"
    for turn, size in enumerate(article.sizes):
        key = size_key(article.number, size)
        own = events[key]
        reversed_event = (_reversed_event(line, events, own)
                          if (article.number, turn) == REVERSED[:2]
                          else None)
        found += [(day, key, legacy, count) for day, count in own
                  if day < line.opening]
        found += _size(line, article, turn, size, key, own, opportunities,
                       taken, legacy, reversed_event)
    if found:
        line.add(line.opening, BATCH, RecordBatch, user="klehmann",
                 key=legacy, substance=article.substance, source="made",
                 number=f"{LEGACY_PREFIX}{article.number}", supplier="",
                 supplier_article_number="", supplier_batch="", unit="",
                 amount=None, location="", date=None)
    for position in sorted(yields):
        synthesis = article.syntheses[position]
        key = f"{article.number}#{position}"
        moved = Decimal(synthesis.moved[1]) if synthesis.moved else 0
        rest = Decimal(synthesis.rest)
        _product(line, key, article.substance, article.vessel_unit,
                 taken[position] + moved + rest,
                 synthesis, numbers[(article.number, position)])
        if synthesis.moved:
            offset, _amount = synthesis.moved
            line.add(line.day(offset), TRANSFER, Transfer,
                     user=staff(offset), vessel=key, amount=moved,
                     location=synthesis.location)
        if synthesis.flask and rest and synthesis.ended is not None:
            line.add(line.day(synthesis.ended), DISPOSAL, Dispose,
                     user=synthesis.assignee or synthesis.by, vessel=key,
                     amount=rest, note=line.text((
                         "Rückstand bei der Aufarbeitung entsorgt.",
                         "Residue discarded during work-up.")))
    if article.number == CORRECTED_VESSEL[0]:
        _, position, offset, less = CORRECTED_VESSEL
        rest = Decimal(article.syntheses[position].rest)
        line.add(line.day(offset), VESSEL_CORRECTION, CorrectVessel,
                 user=staff(offset), vessel=f"{article.number}#{position}",
                 amount=rest - Decimal(less),
                 note=line.text(NOTES["vessel correction"]))
    return found


def _product(line: _Timeline, key: str, substance: DemoSubstance, unit: str,
             amount: Decimal, synthesis: _Synthesis, number: str) -> None:
    """Record the product batch KEY of SYNTHESIS, of the substance
    SUBSTANCE with the number NUMBER, from the last stage's run
    of its order, yielding AMOUNT in UNIT, on the day the synthesis
    records it: in its flask, or stored at its location."""
    recorded = line.day(synthesis.recorded if synthesis.recorded
                        is not None else synthesis.ended)
    line.add(recorded, BATCH, RecordBatch, user=synthesis.by, key=key,
             substance=substance, source="made", number=number,
             supplier="", supplier_article_number="", supplier_batch="",
             unit=unit, amount=amount,
             location="" if synthesis.flask else synthesis.location,
             date=recorded, run=(key, _last(synthesis), 1))


def _all_demand_events(line: _Timeline) -> dict[str, list[tuple[date, int]]]:
    """Return the events by item, with a handout on the final day if
    the week would end without open deliveries."""
    history = quarter_start(back(quarter_of(line.opening), 1))
    events = {
        size_key(article.number, size): _demand_events(line, size, history)
        for article in ARTICLES for size in article.sizes
    }
    friday = _friday(line.today)
    if friday > line.today:
        friday -= timedelta(days=7)
    if not any(day >= friday for rows in events.values() for day, _ in rows):
        events["CH-0010/1g"].append((line.today, 1))
    return events


def _friday(day: date) -> date:
    """Return the Friday on or after DAY."""
    return day + timedelta(days=(4 - day.weekday()) % 7)


def _collection_day(day: date) -> date:
    """Return the Friday that collects a delivery made on DAY."""
    return _friday(day + timedelta(days=1))


def _recipient(line: _Timeline, day: date) -> str:
    """Return the recipient of a handout made on DAY, empty for own use."""
    if day < line.opening:
        friday = _friday(day)
    else:
        friday = _collection_day(day)
        offset = (day - line.opening).days
        if friday <= line.today and offset % 11 == 0:
            return ""
    index = friday.toordinal() // 7 + (day.weekday() in (0, 2))
    return RECIPIENTS[index % len(RECIPIENTS)][0]


def _reversed_event(line: _Timeline, events: dict[str, list[tuple[date, int]]],
                    own: list[tuple[date, int]]) -> int:
    """Return the position of the single-container event to reverse.

    The event is indexed among current events for the item. Its Friday
    also collects at least one other event for the same recipient.
    """
    by_note = Counter((_collection_day(day), recipient)
                      for rows in events.values() for day, _ in rows
                      if day >= line.opening
                      and (recipient := _recipient(line, day)))
    current = [(day, count) for day, count in own if day >= line.opening]
    for position, (day, count) in enumerate(current):
        if position >= REVERSED[2] and count == 1 and by_note[
                _collection_day(day), _recipient(line, day)] > 1:
            return position
    raise ValueError("No delivery to reverse on a shared weekly note")


def _demand_events(line: _Timeline, size: _Size, history: date
            ) -> list[tuple[date, int]]:
    """Return the events of SIZE from HISTORY to before the seeding day.

    Historical events in the days between the last historical Friday
    and the opening are dated that Friday.
    """
    if not size.gap:
        return []
    found = []
    last_friday = _friday(line.opening) - timedelta(days=7)
    day = history + timedelta(days=size.phase)
    turn = 0
    while day < line.today:
        if size.opened == 0 or day >= line.day(size.opened):
            ordered = min(day, last_friday) if day < line.opening else day
            found.append((ordered, size.sizes[turn % len(size.sizes)]))
            turn += 1
        day += timedelta(days=size.gap)
    return found


def _size(line: _Timeline, article: _Article, turn: int, size: _Size,
          key: str, events: list[tuple[date, int]],
          opportunities: list[tuple[int, int]],
          taken: dict[int, Decimal], legacy: str,
          reversed_event: int | None
          ) -> list[tuple[date, str, str, int]]:
    """Add the opening count, entered consumption, fillings and
    corrections of the item KEY, so that its stock covers its EVENTS
    and leaves ``size.final`` before any seeding-day handout. Return
    the lines of its events from the opening on, each a day, KEY, a
    batch key and a count.

    The opening count is of unknown batch. LEGACY is the key of the
    article's batch of old stock, which a line names for containers of
    unknown batch.

    Each filling except the last covers demand until the next filling
    and adds enough stock for the largest event. The last filling
    leaves the expected final stock. Raise ValueError if stock would
    fall below zero or end above its final value.
    """
    opened = line.day(size.opened)
    current = [(day, count) for day, count in events if day >= opened]
    reversal_day = None
    if reversed_event is not None:
        delivered_on, returned = current[reversed_event]
        reversal_day = _collection_day(delivered_on) + timedelta(days=1)
    correction = (line.day(CORRECTED[2])
                  if (article.number, turn) == CORRECTED[:2] else None)
    demand: dict[date, int] = defaultdict(int)
    for day, count in current:
        demand[day] += count
    if reversal_day is not None:
        demand[reversal_day] -= returned
    if correction:
        demand[correction] += 1
    fills = [(line.day(offset), position) for offset, position
             in opportunities if line.day(offset) >= opened] \
        if size.filled else []
    horizon = line.today + timedelta(days=1)
    final = size.final - demand[line.today]
    ends = [day for day, _ in fills[1:]] + [horizon]
    cushion = max(size.sizes, default=0)

    def between(start: date, end: date) -> int:
        return sum(count for day, count in demand.items()
                   if start <= day < end)

    first = fills[0][0] if fills else horizon
    opening = between(opened, first) + (cushion if fills else final)
    stock = opening - between(opened, first)
    booked: list[tuple[date, int, int]] = []
    for (day, position), end in zip(fills, ends):
        count = between(day, end) - stock + (
            final if end == horizon else cushion)
        if count < 0 and end == horizon:
            raise ValueError(f"{key} ends above its final stock")
        if count > 0:
            booked.append((day, position, count))
            stock += count
        stock -= between(day, end)
    _check(key, opening, booked, demand)
    line.add(opened, ITEM, OpenItem, user=staff(size.opened, turn),
             key=key, substance=article.substance,
             article_number=article.article_number,
             place=place(article, turn),
             category=article.category,
             size=Decimal(size.size), unit=size.unit, quantity=opening)
    for day, position, count in booked:
        amount = amount_of(article, size, count)
        taken[position] += amount
        line.add(day, FILL, Fill, user=staff((day - line.opening).days,
                                             turn),
                 item=key, vessel=f"{article.number}#{position}",
                 count=count, amount=amount)
    lines, corrected = _share_out(
        opening, [(day, f"{article.number}#{position}", count)
                  for day, position, count in booked],
        current, reversed_event, reversal_day, correction, legacy, key)
    if corrected:
        line.add(correction, CORRECTION, Correct,
                 user=staff(CORRECTED[2]), item=key, batch=corrected[0],
                 count=corrected[1], note=line.text(NOTES["correction"]))
    if size.opened == 0 and (size.gap or size.rate):
        _entered(line, key, size, turn)
    if size.status != "active":
        line.add(line.day(size.set_aside), STATUS, SetStatus,
                 user="klehmann", item=key, status=size.status)
    if reversal_day is not None:
        (batch, _count), = lines[reversed_event]
        line.add(reversal_day, REVERSAL, ReverseDelivery,
                 user=staff((reversal_day - line.opening).days),
                 item=key, batch=batch, day=current[reversed_event][0],
                 note=line.text(NOTES["reversed delivery"]))
    return [(event[0], key, batch, count)
            for event, split in zip(current, lines)
            for batch, count in split]


def _share_out(opening: int, fills: list[tuple[date, str, int]],
               events: list[tuple[date, int]], reversed_event: int | None,
               reversal_day: date | None, corrected: date | None,
               legacy: str, key: str
               ) -> tuple[list[list[tuple[str, int]]],
                          tuple[str | None, int] | None]:
    """Follow the shares of the item KEY through the day's changes and
    return the batches of each of its EVENTS, and the correction.

    The item opens with OPENING containers of unknown batch. FILLS are
    a day, a batch key and a count each; EVENTS a day and a count each.
    An event draws from the batches filled last first; what they do not
    hold it takes from the item's old stock, naming the batch LEGACY,
    which the booking fills from the containers of unknown batch. An
    event that no single batch covers is several lines. The event
    REVERSED_EVENT, a position or None, must come from one batch and
    returns its containers on REVERSAL_DAY. On the day
    CORRECTED, or none, one container is found missing from the share
    of unknown batch, or from the largest share when that holds none.

    Return, for each event, the pairs of a batch key and a count that
    its lines hold, and the correction as the batch key, None for
    unknown batch, and the count its share is set to. Raise ValueError
    when an event is not covered.
    """
    bookings = [(day, FILL, n, "fill", (batch, count))
                for n, (day, batch, count) in enumerate(fills)]
    bookings += [(day, DELIVERY, n, "event", n)
                 for n, (day, _count) in enumerate(events)]
    if reversed_event is not None:
        bookings.append(
            (reversal_day, REVERSAL, 0, "reversal", reversed_event))
    if corrected is not None:
        bookings.append((corrected, CORRECTION, 0, "correction", None))
    held: dict[str | None, int] = {None: opening}
    recency: dict[str, int] = {}
    lines: list[list[tuple[str, int]]] = [[] for _ in events]
    correction = None
    for turn, (day, _rank, _n, kind, what) in enumerate(
            sorted(bookings, key=lambda booking: booking[:3])):
        if kind == "fill":
            held[what[0]] = held.get(what[0], 0) + what[1]
            recency[what[0]] = turn
        elif kind == "event":
            remaining = events[what][1]
            known = sorted((batch for batch, count in held.items()
                            if batch not in (None, legacy) and count),
                           key=lambda batch: recency[batch], reverse=True)
            for batch in [*known, legacy]:
                own = held.get(batch, 0)
                take = min(remaining, own + (held[None]
                                             if batch == legacy else 0))
                if take == 0:
                    continue
                if batch == legacy:
                    held[None] -= max(take - own, 0)
                    own = max(own, take)
                held[batch] = own - take
                lines[what].append((batch, take))
                remaining -= take
            if remaining:
                raise ValueError(f"{key} runs out on {day}")
        elif kind == "reversal":
            if len(lines[what]) != 1:
                raise ValueError(f"{key} needs a delivery in one batch")
            (batch, count), = lines[what]
            held[batch] += count
        else:
            target = None if held[None] else max(
                held, key=lambda batch: held[batch])
            held[target] -= 1
            correction = (target, held[target])
    return lines, correction


def place(article: _Article, turn: int) -> str:
    """The storage place key of the size at TURN of ARTICLE: a box of
    its own under the article's compartment."""
    position = ARTICLES.index(article)
    return f"box-{3 * position + turn + 1}"


def _check(key: str, opening: int, booked: list[tuple[date, int, int]],
           demand: dict[date, int]) -> None:
    """Raise ValueError when the stock of KEY, starting at OPENING, with
    the fillings BOOKED made before each day's deliveries and the net
    DEMAND of each day, falls below zero on some day."""
    filled: dict[date, int] = defaultdict(int)
    for day, _position, count in booked:
        filled[day] += count
    stock = opening
    for day in sorted({*filled, *demand}):
        stock += filled[day] - demand.get(day, 0)
        if stock < 0:
            raise ValueError(f"{key} runs out on {day}")


def _entered(line: _Timeline, key: str, size: _Size, turn: int) -> None:
    """Add the entered consumption of KEY for the quarters
    ``size.entered`` counts back from the opening's quarter, by default
    the seven from the eighth before it to the second."""
    opening = quarter_of(line.opening)
    for index, count in enumerate(size.entered):
        year, quarter = back(opening, count)
        value = max(0, round(size.per_quarter * VARIATION[index]))
        offset = 1 + (turn * 3 + index) % (ENTRY_DAYS - 2)
        line.add(line.day(offset), ENTRY, EnterConsumption,
                 user=FIRST_WEEKS[index % 2] if index % 3 else "klehmann",
                 item=key, year=year, quarter=quarter, count=value)


def _intermediate(line: _Timeline, intermediate: _Intermediate,
                  numbers: dict[tuple[str, Any], str]) -> None:
    """Add the order of INTERMEDIATE and the batch it yields the day it
    ends, recorded from its run and stored; beside it, when the
    intermediate has a supplier, the batch bought from it that day."""
    synthesis = intermediate.synthesis
    key = f"{intermediate.substance.name}#0"
    _order(line, key, intermediate.substance, synthesis)
    _product(line, key, intermediate.substance, intermediate.unit,
             Decimal(intermediate.made or intermediate.amount), synthesis,
             numbers[(intermediate.substance.name, 0)])
    if intermediate.supplier:
        made = line.day(synthesis.ended)
        line.add(made, BATCH, RecordBatch, user=synthesis.by,
                 key=f"{key}/bought", substance=intermediate.substance,
                 source="bought", number="",
                 supplier=SUPPLIER_KEYS[intermediate.supplier],
                 supplier_article_number=intermediate.article,
                 supplier_batch=intermediate.batch, unit=intermediate.unit,
                 amount=Decimal(intermediate.amount),
                 location=synthesis.location, date=made)


def _loose(line: _Timeline, numbers: dict[tuple[str, Any], str]) -> None:
    """Record the LOOSE batches, each without a run, with its stored
    vessel."""
    for index, found in enumerate(LOOSE):
        line.add(line.day(found.entered), BATCH, RecordBatch, user=found.by,
                 key=f"loose#{index}", substance=found.substance,
                 source="made", number=numbers[("loose", index)],
                 supplier="", supplier_article_number="", supplier_batch="",
                 unit=found.unit, amount=Decimal(found.amount),
                 location=found.location,
                 date=line.day(found.made))


def _run_batches(line: _Timeline, key: str, synthesis: _Synthesis,
                 numbers: dict[tuple[str, Any], str]) -> None:
    """Add the run batches of SYNTHESIS and their flask movements."""
    for index, made in enumerate(synthesis.run_batches):
        vessel = f"{key}/{index}"
        line.add(line.day(made.made), BATCH, RecordBatch, user=synthesis.by,
                 key=vessel, substance=made.substance, source="made",
                 number=numbers[(key, index)], supplier="",
                 supplier_article_number="", supplier_batch="",
                 unit=made.unit, amount=Decimal(made.amount),
                 location=synthesis.location if made.stored else "",
                 date=line.day(made.made),
                 run=(key, made.position, made.run))
        if made.discard:
            line.add(line.day(made.made), DISPOSAL, Dispose,
                     user=synthesis.assignee or synthesis.by, vessel=vessel,
                     amount=Decimal(made.amount), note=line.text((
                         "Zu geringe Ausbeute.",
                         "Yield too low to continue.")))
        for offset, position, amount in made.withdrawals:
            line.add(line.day(offset), WITHDRAWAL, Withdraw,
                     user=synthesis.assignee or synthesis.by,
                     vessel=vessel, order=key, position=position,
                     amount=Decimal(amount))


def _order(line: _Timeline, key: str, substance: DemoSubstance,
           synthesis: _Synthesis) -> None:
    """Add SYNTHESIS of SUBSTANCE to LINE as order KEY and its work.

    Stage and follow-up completions use their recorded days. An order
    without a sequence that starts has at least one stage. An end follows
    the day's bookings and precedes any follow-up completion.
    """
    free_stages = 0
    if not synthesis.sequence:
        free_stages = synthesis.stage_count or int(
            synthesis.started is not None)
    fields: dict[str, Any] = {
        "substance": substance, "assignee": synthesis.assignee,
        "priority": synthesis.priority, "note": line.text(synthesis.note),
        "sequence": synthesis.sequence,
        "start_step": synthesis.start_step}
    if synthesis.planned_start is not None:
        fields["planned_start"] = line.day(synthesis.planned_start)
    if synthesis.started is not None and \
            synthesis.started <= synthesis.created:
        fields["started"] = line.day(synthesis.started)
    line.add(line.day(synthesis.created), ORDER, SaveOrder,
             user=synthesis.by, key=key, fields=fields,
             free_stages=free_stages)
    later: list[tuple[int, dict[str, Any]]] = []
    if synthesis.started is not None and \
            synthesis.started > synthesis.created:
        later.append((synthesis.started,
                      {"started": line.day(synthesis.started)}))
    if synthesis.ended is not None:
        later.append((synthesis.ended, {"ended": line.day(synthesis.ended)}))
        if synthesis.failed is None and synthesis.cancelled is None:
            for kind, completed in (("report", synthesis.report),
                                    ("qc", synthesis.qc)):
                user = synthesis.assignee or synthesis.by
                line.add(line.day(synthesis.ended), END, OrderFollowUp,
                         user=user, key=key, task_kind=kind, complete=False)
                if completed is not None:
                    line.add(line.day(completed), STATUS, OrderFollowUp,
                             user=user, key=key, task_kind=kind,
                             complete=True)
    if synthesis.failed is not None:
        later.append((synthesis.failed, {
            "ended": line.day(synthesis.failed), "failed": True}))
    if synthesis.cancelled is not None:
        later.append((synthesis.cancelled, {"cancelled": True}))
    if (synthesis.sequence == "SEQ-0002" and synthesis.run_batches
            and synthesis.ended is None and synthesis.failed is None
            and synthesis.cancelled is None):
        line.add(line.day(synthesis.run_batches[0].made), STATUS,
                 RunningOrderWork, user=synthesis.assignee or synthesis.by,
                 key=key)
    for offset, change in sorted(later, key=lambda entry: entry[0]):
        line.add(line.day(offset), END if "ended" in change else ORDER,
                 SaveOrder, user=synthesis.assignee or synthesis.by,
                 key=key, fields=change)
    for worked in synthesis.journal:
        line.add(line.day(worked.day), ORDER, NameRunEntry,
                 user=synthesis.assignee or synthesis.by, order=key,
                 position=worked.stage, number=worked.number,
                 entry=worked.entry)
        line.add(line.day(worked.day), STATUS, FinishRun,
                 user=synthesis.assignee or synthesis.by, order=key,
                 position=worked.stage, number=worked.number,
                 failed=worked.failed)
    for offset, done in synthesis.stages_done:
        line.add(line.day(offset), STATUS, FinishOrderStages,
                 user=synthesis.assignee or synthesis.by, key=key,
                 count=done)


def _notes(line: _Timeline, events: list[tuple[date, str, str, int]]
           ) -> None:
    """Add handouts and each recipient's historical and current notes.

    EVENTS contains the day, item, batch and count of each delivery.
    Notes are numbered by date and recipient and include a reversed
    historical copy.
    """
    historical: dict[tuple[date, str], dict[tuple[str, str], int]]
    historical = defaultdict(
        lambda: defaultdict(int))
    current: set[tuple[date, str]] = set()
    for day, item, batch, count in events:
        recipient = _recipient(line, day)
        if day < line.opening:
            historical[_friday(day), recipient][item, batch] += count
        else:
            line.add(day, DELIVERY, BookDelivery,
                     user=staff((day - line.opening).days), item=item,
                     batch=batch, count=count, recipient=recipient,
                     own_use=not recipient)
            friday = _collection_day(day)
            if recipient and friday <= line.today:
                current.add((friday, recipient))

    recipient_label = {
        key: line.text((label_de, label))
        for key, label, label_de in RECIPIENTS
    }
    keys = sorted(
        historical.keys() | current,
        key=lambda key: (key[0], recipient_label[key[1]].casefold(),
                         recipient_label[key[1]]))
    historical_keys = [key for key in keys if key in historical]
    duplicate = (historical_keys[DUPLICATED]
                 if len(historical_keys) > DUPLICATED else None)
    numbered = [(key, False) for key in keys]
    if duplicate is not None:
        numbered.insert(keys.index(duplicate) + 1, (duplicate, True))
    counters: dict[int, int] = defaultdict(int)
    original = ""
    for position, (key, copy) in enumerate(numbered):
        day, recipient = key
        counters[day.year] += 1
        number = f"LS-{day.year}-{counters[day.year]:03d}"
        if key in current:
            line.add(day, NOTE, CollectNote,
                     user=staff((day - line.opening).days), number=number,
                     recipient=recipient)
            continue
        offset = 2 + position % (ENTRY_DAYS - 4)
        lines = tuple((item, batch, count)
                      for (item, batch), count in sorted(
                          historical[key].items()))
        line.add(line.day(offset), HISTORICAL, BookNote,
                 user=FIRST_WEEKS[position % 2], number=number, day=day,
                 recipient=recipient, lines=lines)
        if copy:
            line.add(line.day(ENTRY_DAYS - 1), REVERSAL, ReverseNote,
                     user="klehmann", number=number,
                     note=line.text(NOTES["duplicate"]).format(
                         number=original))
        elif key == duplicate:
            original = number
