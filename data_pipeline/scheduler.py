"""
VendorPulse - Scheduled ingestion worker.

Re-ingests weather + news and recomputes live predictions every INGESTION_INTERVAL_MINUTES
(default 180). Predictions are written to the prediction log by the API layer.

Run:  python -m data_pipeline.scheduler          (loop)
      python -m data_pipeline.scheduler --once   (single pass, e.g. from a cron job)
"""

import logging
import os
import sys
import time

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("VendorPulse.IngestionWorker")


def run_cycle():
    from backend.app.api.endpoints import refresh_pipeline
    payload = refresh_pipeline()
    logger.info(f"Ingestion pass complete (weather: {payload['sources']['weather']}, news: {payload['sources']['news']})")
    for z in payload["zones"]:
        logger.info(f"  [{z['block_code']}] {z['name']}: {z['status']} {z['collapse_probability']}% in {z['time_to_collapse_hours']}h")
    return payload


def main():
    interval = int(os.getenv("INGESTION_INTERVAL_MINUTES", "180")) * 60
    if "--once" in sys.argv:
        run_cycle()
        return
    logger.info(f"Ingestion worker started, interval {interval}s")
    while True:
        try:
            run_cycle()
        except Exception as e:
            logger.error(f"Ingestion cycle failed: {e}", exc_info=True)
        time.sleep(interval)


if __name__ == "__main__":
    main()
