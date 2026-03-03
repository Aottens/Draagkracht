from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class SplitMode(str, Enum):
    draagkracht = "draagkracht"
    override = "override"


class LineType(str, Enum):
    expense = "expense"
    income = "income"


# ── Person ────────────────────────────────────────────────────────────────────

class PersonOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class PersonUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


# ── Category ──────────────────────────────────────────────────────────────────

class CategoryOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class CategoryUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


# ── Template ──────────────────────────────────────────────────────────────────

class TemplateBase(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0)
    category_id: int
    notes: Optional[str] = None
    split_mode: SplitMode = SplitMode.draagkracht
    override_share_a: Optional[float] = None
    override_share_b: Optional[float] = None
    line_type: LineType = LineType.expense

    @model_validator(mode="after")
    def check_override(self):
        if self.split_mode == SplitMode.override:
            if self.override_share_a is None or self.override_share_b is None:
                raise ValueError("override_share_a en override_share_b zijn verplicht bij split_mode=override")
            a = Decimal(str(self.override_share_a)).quantize(Decimal("0.01"))
            b = Decimal(str(self.override_share_b)).quantize(Decimal("0.01"))
            if a + b != Decimal("100.00"):
                raise ValueError(f"override_share_a + override_share_b moet exact 100.00 zijn, maar is {a + b}")
            if a < Decimal("0") or b < Decimal("0"):
                raise ValueError("Override percentages mogen niet negatief zijn")
        return self


class TemplateCreate(TemplateBase):
    active: bool = True


class TemplateUpdate(TemplateBase):
    active: bool = True


class TemplateOut(BaseModel):
    id: int
    description: str
    amount: float
    category_id: int
    category_name: str
    notes: Optional[str]
    split_mode: str
    override_share_a: Optional[float]
    override_share_b: Optional[float]
    active: bool
    line_type: str

    model_config = {"from_attributes": True}


# ── Period ────────────────────────────────────────────────────────────────────

class PeriodCreate(BaseModel):
    salary_a: float = Field(gt=0)
    salary_b: float = Field(gt=0)


class PeriodSalaryUpdate(BaseModel):
    salary_a: float = Field(gt=0)
    salary_b: float = Field(gt=0)


class PeriodOut(BaseModel):
    id: int
    start_datetime: str
    end_datetime: str
    salary_a: float
    salary_b: float
    share_a: float
    share_b: float

    model_config = {"from_attributes": True}


# ── Period Line ───────────────────────────────────────────────────────────────

class PeriodLineBase(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0)
    category_id: int
    notes: Optional[str] = None
    split_mode: SplitMode = SplitMode.draagkracht
    override_share_a: Optional[float] = None
    override_share_b: Optional[float] = None
    line_type: LineType = LineType.expense

    @model_validator(mode="after")
    def check_override(self):
        if self.split_mode == SplitMode.override:
            if self.override_share_a is None or self.override_share_b is None:
                raise ValueError("override_share_a en override_share_b zijn verplicht bij split_mode=override")
            a = Decimal(str(self.override_share_a)).quantize(Decimal("0.01"))
            b = Decimal(str(self.override_share_b)).quantize(Decimal("0.01"))
            if a + b != Decimal("100.00"):
                raise ValueError(f"override_share_a + override_share_b moet exact 100.00 zijn, maar is {a + b}")
            if a < Decimal("0") or b < Decimal("0"):
                raise ValueError("Override percentages mogen niet negatief zijn")
        return self


class PeriodLineCreate(PeriodLineBase):
    payer_person_id: Optional[int] = None
    paid_status: bool = False


class PeriodLineUpdate(PeriodLineBase):
    payer_person_id: Optional[int] = None
    paid_status: bool = False


class PayerUpdate(BaseModel):
    payer_person_id: Optional[int] = None
    paid_status: bool = False


class PeriodLineOut(BaseModel):
    id: int
    period_id: int
    template_id: Optional[int]
    description: str
    amount: float
    category_id: int
    category_name: str
    notes: Optional[str]
    split_mode: str
    override_share_a: Optional[float]
    override_share_b: Optional[float]
    payer_person_id: Optional[int]
    payer_name: Optional[str]
    paid_status: bool
    line_type: str

    model_config = {"from_attributes": True}


# ── Balance ───────────────────────────────────────────────────────────────────

class BalanceLineDetail(BaseModel):
    id: int
    description: str
    amount: float
    category_name: str
    split_mode: str
    payer_id: Optional[int]
    payer_name: Optional[str]
    computed_share_a: float
    computed_share_b: float
    balance_effect: float
    line_type: str


class BalanceOut(BaseModel):
    period_id: int
    period_start: str
    period_end: str
    person_a_name: str
    person_b_name: str
    share_a_pct: float
    share_b_pct: float
    lines: list[BalanceLineDetail]
    net_balance: float
    net_direction: str
    lines_without_payer: int
    total_income: float
    total_expenses: float
    total_extra_income: float
    net_remaining: float


# ── Dashboard ────────────────────────────────────────────────────────────────


class DashboardPeriodSummary(BaseModel):
    period_id: int
    label: str                    # "jan 2025"
    start_datetime: str
    total_expenses: float
    total_income: float           # extra inkomsten (line_type='income')
    net_balance: float            # absoluut bedrag
    net_direction: str            # "B betaalt A" / "A betaalt B" / "Verrekend"


class DashboardCategoryBreakdown(BaseModel):
    category_name: str
    total_amount: float
    line_count: int


class DashboardOut(BaseModel):
    person_a_name: str
    person_b_name: str
    periods: list[DashboardPeriodSummary]
    category_breakdown: list[DashboardCategoryBreakdown]
    grand_total_expenses: float
    grand_total_income: float
    avg_monthly_expenses: float


# ── CSV Import ────────────────────────────────────────────────────────────────


class CsvTransaction(BaseModel):
    """Eén rij uit het bankafschrift."""
    date: str                     # YYYY-MM-DD
    amount: float                 # positief=bij, negatief=af
    counterparty: str             # naam tegenpartij
    description: str              # omschrijving 1+2+3 samengevoegd


class CsvMatchResult(BaseModel):
    """Resultaat van matching voor één transactie."""
    transaction: CsvTransaction
    matched_line_id: int | None = None
    matched_line_description: str | None = None
    confidence: float = 0.0       # 0-100
    match_type: str = "none"      # "exact", "fuzzy", "none"


class CsvImportPreview(BaseModel):
    """Preview van alle matches voor review."""
    period_id: int
    matched: list[CsvMatchResult]       # confidence >= 70
    maybe_matched: list[CsvMatchResult]  # confidence 30-69
    unmatched: list[CsvMatchResult]      # confidence < 30
    skipped: int                         # transacties buiten datumbereik


class CsvConfirmMatch(BaseModel):
    """Bevestiging van één match."""
    line_id: int
    mark_paid: bool = True


class CsvConfirmImport(BaseModel):
    """Bevestiging van de hele import."""
    matches_to_apply: list[CsvConfirmMatch]
    new_lines: list[CsvTransaction]      # niet-gematchte als nieuwe regel


# ── Backup ────────────────────────────────────────────────────────────────────

class BackupPersonData(BaseModel):
    id: int
    name: str


class BackupCategoryData(BaseModel):
    id: int
    name: str


class BackupTemplateData(BaseModel):
    id: int
    description: str
    amount: float
    category_id: int
    notes: Optional[str]
    split_mode: str
    override_share_a: Optional[float]
    override_share_b: Optional[float]
    active: bool
    line_type: str = "expense"


class BackupPeriodLineData(BaseModel):
    id: int
    template_id: Optional[int]
    description: str
    amount: float
    category_id: int
    notes: Optional[str]
    split_mode: str
    override_share_a: Optional[float]
    override_share_b: Optional[float]
    payer_person_id: Optional[int]
    paid_status: bool
    line_type: str = "expense"


class BackupPeriodData(BaseModel):
    id: int
    start_datetime: str
    end_datetime: str
    salary_a: float
    salary_b: float
    share_a: float
    share_b: float
    lines: list[BackupPeriodLineData]


class BackupData(BaseModel):
    schema_version: int = 1
    exported_at: str
    persons: list[BackupPersonData]
    categories: list[BackupCategoryData]
    templates: list[BackupTemplateData]
    periods: list[BackupPeriodData]
