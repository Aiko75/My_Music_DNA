from datetime import date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator


def reject_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("Text must not contain a NUL character.")
    return value


CatalogText = Annotated[str, AfterValidator(reject_nul)]
NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300),
                     AfterValidator(reject_nul)]
Duration = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]
WorkRole = Literal["composer", "lyricist", "arranger"]
RecordingRole = Literal["main_artist"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WorkCredit(Input):
    artist_id: UUID
    role: WorkRole


class RecordingCredit(Input):
    artist_id: UUID
    role: RecordingRole


class WorkFields(Input):
    original_release_date: date | None = None
    description: Annotated[str, StringConstraints(max_length=4000), AfterValidator(reject_nul)] | None = None


class WorkCreate(WorkFields):
    title: NonBlank
    credits: list[WorkCredit] = Field(default_factory=list, max_length=50)
    confirm_distinct: bool = Field(default=False, strict=True)


class WorkPatch(WorkFields):
    title: NonBlank | None = None

    @model_validator(mode="after")
    def require_non_null_title_when_supplied(self) -> Self:
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("Work title cannot be null.")
        return self


class RecordingPatch(Input):
    title: NonBlank | None = None
    version_label: NonBlank | None = None
    duration_ms: Duration | None = None
    release_date: date | None = None


class RecordingCreate(RecordingPatch):
    credits: list[RecordingCredit] = Field(default_factory=list, max_length=50)
    confirm_distinct: bool = Field(default=False, strict=True)


class CreditDetail(BaseModel):
    artist_id: UUID
    role: str
    verification_status: str


class WorkDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    original_release_date: date | None
    description: str | None
    recording_count: int
    credits: list[CreditDetail]
    review_status: str | None
    reviewed_at: datetime | None
    review_after: datetime | None
    created_at: datetime
    updated_at: datetime


class RecordingDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    work_id: UUID
    title: str | None
    version_label: str | None
    duration_ms: int | None
    release_date: date | None
    credits: list[CreditDetail]
    created_at: datetime
    updated_at: datetime


class Page[T](BaseModel):
    items: list[T]
    limit: int
    offset: int
    has_more: bool
