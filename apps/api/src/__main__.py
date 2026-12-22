import sys

import uvicorn

from .config import load_settings
from .main import create_app


def main() -> int:
    try:
        settings = load_settings()
    except RuntimeError:
        print('{"level":"error","event":"api.config_invalid"}', file=sys.stderr)
        return 1

    uvicorn.run(
        create_app(settings),
        host="127.0.0.1",
        port=settings.api_port,
        access_log=False,
        timeout_graceful_shutdown=5,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
