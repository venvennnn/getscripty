import logging

from redis import Redis
from rq import Queue, Worker

from scripty_api.logging_config import setup_logging
from scripty_api.settings import get_settings
from scripty_worker.runtime import get_runtime


def main() -> None:
    settings = get_settings()
    setup_logging(settings)
    runtime = get_runtime()
    logging.getLogger("scripty.worker").info(
        "worker starting",
        extra={"runtime": runtime.describe()["kind"], "models": "not loaded"},
    )
    connection = Redis.from_url(settings.redis_url)
    queue = Queue("scripty", connection=connection)
    worker = Worker([queue], connection=connection)
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
