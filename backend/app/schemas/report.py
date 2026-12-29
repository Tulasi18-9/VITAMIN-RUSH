import uuid
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.biomarkers import BY_ID, TESTS
from app.schemas.food import Recommendation

TestId = Literal[tuple(t.id for t in TESTS)]
Amount = Annotated[float, Field(ge=0, le=1_000_000, allow_inf_nan=False)]
Status = Literal["below", "within", "above", "no_range"]


class TestInfo(BaseModel):
    id: str
    label: str
    units: list[str]


class ResultInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    test: TestId
    value: Amount
    unit: str | None = None
    ref_low: Amount | None = None
    ref_high: Amount | None = None

    @model_validator(mode="after")
    def fits_together(self):
        if self.unit is not None and self.unit not in BY_ID[self.test].units:
            raise ValueError("This unit is not used for this test")
        if self.ref_low is not None and self.ref_high is not None and self.ref_low >= self.ref_high:
            raise ValueError("The range must go from low to high")
        return self


class ReportUpdate(BaseModel):
    """The numbers after the person has checked them. Results left out are removed."""

    model_config = ConfigDict(extra="forbid")

    collected_on: date | None
    results: list[ResultInput] = Field(min_length=1, max_length=len(TESTS))

    @field_validator("collected_on")
    @classmethod
    def real_date(cls, value: date | None) -> date | None:
        # One spare day, because the server and the person can be in different time zones.
        if value and not date(1950, 1, 1) <= value <= date.today() + timedelta(days=1):
            raise ValueError("Enter a date that is not in the future")
        return value

    @field_validator("results")
    @classmethod
    def one_of_each(cls, value: list[ResultInput]) -> list[ResultInput]:
        if len({r.test for r in value}) != len(value):
            raise ValueError("Each test can appear only once")
        return value


class ResultRead(BaseModel):
    test: str
    label: str
    value: float | None
    unit: str | None
    ref_low: float | None
    ref_high: float | None
    source_line: str | None
    unclear: bool
    # The rest stays empty until the report has been checked.
    status: Status | None = None
    summary: str | None = None
    about: str | None = None


class ReportSummary(BaseModel):
    id: uuid.UUID
    created_at: datetime
    collected_on: date | None
    checked: bool
    result_count: int
    outside_count: int | None


class ProgressPoint(BaseModel):
    report_id: uuid.UUID
    date: date
    value: float
    ref_low: float | None
    ref_high: float | None
    status: Status


class ProgressSeries(BaseModel):
    """One test in one unit, oldest first. Units are never converted or mixed."""

    test: str
    label: str
    unit: str | None
    points: list[ProgressPoint]


class ProgressRead(BaseModel):
    series: list[ProgressSeries]
    # reports left out, because the numbers are not checked or there is no sample date
    unchecked: int
    undated: int


class Source(BaseModel):
    name: str
    url: str


class FoodGroup(BaseModel):
    id: str
    title: str
    # set when the food explorer can list more foods with it
    nutrient: str | None
    because: list[str]
    tips: list[str]
    source: Source
    items: list[Recommendation]


class ReportFoods(BaseModel):
    """Food ideas for the results outside their printed range."""

    # The diet is needed before any food is suggested. The tips are shown either way.
    needs_diet: bool
    # Whether a meal plan can be made to follow this report.
    can_plan: bool
    groups: list[FoodGroup]
    # Why ideas were held back, for example when more iron could be harmful.
    held: list[str]
    # Outside the range, but food ideas would not be right or useful.
    no_ideas: list[str]
    no_range: list[str]
    notes: list[str]


class ReportRead(BaseModel):
    id: uuid.UUID
    created_at: datetime
    collected_on: date | None
    checked: bool
    read_by: Literal["text", "ocr"]
    results: list[ResultRead]
    notes: list[str]
