from threading import Lock

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError


def make_engine(url: URL) -> Engine:
    return create_engine(
        url,
        connect_args={
            "connect_timeout": 2,
            "options": "-c search_path=public,pg_catalog -c statement_timeout=1500",
        },
        pool_size=5,
        max_overflow=0,
        pool_timeout=2,
        pool_pre_ping=True,
        hide_parameters=True,
    )


class DatabaseProbe:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._lock = Lock()

    def reachable(self) -> bool:
        # One live probe is enough. Concurrent probes fail fast instead of queuing.
        if not self._lock.acquire(blocking=False):
            return False
        try:
            with self.engine.connect() as connection:
                return connection.scalar(text("SELECT 1")) == 1
        except SQLAlchemyError:
            return False
        finally:
            self._lock.release()
