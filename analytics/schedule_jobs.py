import logging
import subprocess
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler


def refresh():
    subprocess.run(["dbt", "build"], check=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(refresh, "cron", minute="*", next_run_time=datetime.now(timezone.utc),
                      coalesce=True, max_instances=1, misfire_grace_time=60)
    scheduler.start()
