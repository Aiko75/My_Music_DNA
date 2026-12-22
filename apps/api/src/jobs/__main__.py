from sqlalchemy.exc import SQLAlchemyError

from ..config import load_settings
from ..http import log_event
from .runner import RunnerBlocked, run_once
from .service import JobError


def main() -> int:
    try:
        settings = load_settings()
    except RuntimeError:
        log_event("info", "error", "runner.config_invalid")
        return 1
    try:
        job = run_once(settings.sqlalchemy_url())
    except RunnerBlocked as error:
        log_event(settings.log_level, "error", "runner.queue_blocked",
                  errorCode=error.code, jobId=str(error.job_id))
        return 1
    except (JobError, SQLAlchemyError):
        log_event(settings.log_level, "error", "runner.attempt_failed")
        return 1
    if job is None:
        log_event(settings.log_level, "info", "runner.no_claim")
    else:
        log_event(settings.log_level, "info", "runner.attempt_finished", jobId=str(job.id), status=job.status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
