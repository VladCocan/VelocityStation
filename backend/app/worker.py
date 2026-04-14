from __future__ import annotations

from app.config.settings import get_settings
from app.core.logging import configure_logging
from app.services.worker_service import WorkerService


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    WorkerService(settings).run_forever()


if __name__ == "__main__":
    main()
