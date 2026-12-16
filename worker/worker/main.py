import logging
import os
import time

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("worker")


def main() -> None:
    queue_name = os.getenv("QUEUE_NAME", "downloads")
    logger.info("worker scaffold started (queue=%s)", queue_name)
    # Stage 4 will replace this loop with real queue consumption.
    while True:
        time.sleep(30)


if __name__ == "__main__":
    main()
