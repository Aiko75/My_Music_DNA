from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

SYNTHETIC_SOURCE = "m1_synthetic_runner"
Counter = Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]
Issue = Literal["INVALID_FIXTURE", "SIMULATED_FAILURE"]
FailureCode = Literal["SYNTHETIC_FAILURE", "RUNNER_INTERRUPTED"]


class JobModel(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class ImportReport(JobModel):
    total_records: Counter | None = None
    processed_count: Counter = 0
    imported_count: Counter = 0
    duplicate_count: Counter = 0
    skipped_count: Counter = 0
    failed_count: Counter = 0
    resolved_count: Counter = 0
    unresolved_count: Counter = 0
    ambiguous_count: Counter = 0
    error_summary: dict[Issue, Counter] | None = None

    @model_validator(mode="after")
    def check_totals(self) -> Self:
        if self.processed_count != self.imported_count + self.duplicate_count + self.skipped_count + self.failed_count:
            raise ValueError("Processed count does not match the report totals.")
        if self.total_records is not None and self.processed_count > self.total_records:
            raise ValueError("Processed count exceeds the total.")
        if self.imported_count != self.resolved_count + self.unresolved_count + self.ambiguous_count:
            raise ValueError("Imported count does not match the resolution totals.")
        if self.error_summary and sum(self.error_summary.values()) > self.failed_count:
            raise ValueError("Error summary exceeds the failed count.")
        return self


class JobOutcome(JobModel):
    status: Literal["completed", "failed"]
    result_status: Literal["success", "partial", "none"]
    error_code: FailureCode | None = None
    report: ImportReport

    @model_validator(mode="after")
    def check_status_and_result(self) -> Self:
        if self.status == "completed":
            if self.result_status == "none" or self.error_code is not None:
                raise ValueError("Invalid completed Job outcome.")
        elif self.result_status == "success" or self.error_code is None:
            raise ValueError("Invalid failed Job outcome.")
        return self


class JobSnapshot(JobModel):
    id: UUID
    type: Literal["import"]
    status: Literal["pending", "running", "completed", "failed"]
    result_status: Literal["success", "partial", "none"] | None
    retry_of_job_id: UUID | None
    error_code: FailureCode | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    heartbeat_at: datetime | None
    report: ImportReport
