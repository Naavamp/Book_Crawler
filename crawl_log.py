"""Thread-safe crawl event logger.

Writes one JSON line per fetched page to crawl_log.jsonl. Open crawl-replay.html
in a browser and load that file to watch the crawl play back.

Line format: {"t": seconds since reset(), "worker": 1, "url": "...", "status": 200, "ms": 340}
"""
import json
import threading
import time

LOG_FILE = "crawl_log.jsonl"

_lock = threading.Lock()   # only one worker thread writes to the file at a time
_t0 = time.time()          # time zero for the replay
_workers = None


def reset(path=LOG_FILE, workers=None):
    """Clear the log, restart the clock, and optionally record configured worker capacity."""
    global _t0, _workers
    with _lock:
        _t0 = time.time()
        _workers = workers
        open(path, "w").close()


def log_fetch(worker, url, status, started, path=LOG_FILE):
    """Call right after a page is fetched, whether it worked or failed.

    worker  -- the worker's number, 1 to settings.workers
    url     -- the page that was fetched
    status  -- HTTP status code (use 500 if the fetch raised an exception)
    started -- time.time() taken just before the fetch began
    """
    event = {
        "t": round(started - _t0, 3),
        "worker": worker,
        "url": url,
        "status": status,
        "ms": round((time.time() - started) * 1000),
    }
    if _workers is not None:
        event["workers"] = _workers
    with _lock:
        with open(path, "a") as f:
            f.write(json.dumps(event) + "\n")
