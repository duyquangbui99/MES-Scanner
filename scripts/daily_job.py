"""The morning job (D7): wait for the network, download the missing fresh MES days (retrying on network errors), then run the next-morning
shadow scanner on every finished session it has not finished yet.

    uv run python scripts/daily_job.py
    scripts/schedule-fresh-data.sh install    # launchd: 6:30, with catch-up runs at 9:30, 13:30 and 19:30

Every step is idempotent, so running it many times a day is safe and cheap: the download fetches only days that have no file yet (each file
is written whole or not at all), and the shadow scanner skips finished sessions and completes an interrupted one without duplicating a
forecast or an outcome. A lock stops two runs from overlapping. The shadow step runs only after a successful download. The result of each
run goes to data/daily_status.json (scripts/doctor.py reads it). Buys nothing beyond the daily download; never evaluates pre-registration v3.
"""

from __future__ import annotations

import fcntl
import json
import socket
import sys
import time
import traceback
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

STATUS = ROOT / "data" / "daily_status.json"
LOCK = ROOT / "data" / "live" / "daily.lock"
HOST, PORT = "hist.databento.com", 443
NETWORK_WAIT, NETWORK_STEP = 30 * 60, 15  # seconds: how long to wait for the network after a wake, and how often to look
RETRY_DELAYS = (60, 300, 900)             # seconds between download attempts after a network error


def network_up(host: str = HOST, port: int = PORT, timeout: float = 5.0) -> bool:
    """The vendor's host resolves and accepts a connection."""
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except OSError:
        return False


def wait_for_network(up: Callable[[], bool] = network_up, sleep: Callable[[float], None] = time.sleep, limit: float = NETWORK_WAIT,
                     step: float = NETWORK_STEP) -> float | None:
    """Seconds waited until the network answered, or None if it did not within `limit`."""
    waited = 0.0
    while not up():
        if waited >= limit:
            return None
        sleep(step)
        waited += step
    return waited


def transient(e: BaseException) -> bool:
    """A network problem worth retrying: connection, DNS, timeouts, the vendor's server errors. Not a bad key or a refused request."""
    try:
        from databento.common.error import BentoClientError, BentoError
    except ImportError:  # pragma: no cover
        BentoClientError = BentoError = ()  # noqa: N806
    if BentoClientError and isinstance(e, BentoClientError):
        return False
    return isinstance(e, (OSError, TimeoutError)) or bool(BentoError and isinstance(e, BentoError))


def with_retries(fn: Callable[[], int], delays=RETRY_DELAYS, sleep: Callable[[float], None] = time.sleep, log=print) -> tuple[int, int, str | None]:
    """Runs `fn` until it returns, retrying after a transient error. Returns (exit code, attempts, last error). A non-transient error is
    not retried: exit code 1 with the error."""
    for attempt in range(1, len(delays) + 2):
        try:
            return int(fn() or 0), attempt, None
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
            if not transient(e) or attempt > len(delays):
                log(f"attempt {attempt} failed, giving up: {err}")
                return 1, attempt, err
            log(f"attempt {attempt} failed ({err}); retrying in {delays[attempt - 1]} s")
            sleep(delays[attempt - 1])
    raise AssertionError("unreachable")


def run(download: Callable[[], int], shadow: Callable[[], int], up: Callable[[], bool] = network_up, sleep=time.sleep, log=print) -> dict:
    """One morning run: network, download, shadow. Returns the status written to data/daily_status.json."""
    st: dict = {"started": datetime.now().isoformat(timespec="seconds")}
    waited = wait_for_network(up, sleep)
    st["network_wait_s"] = waited
    if waited is None:
        st.update(ok=False, failed="network", detail=f"{HOST} unreachable for {NETWORK_WAIT // 60} minutes")
        return st
    code, attempts, err = with_retries(download, sleep=sleep, log=log)
    st["download"] = {"exit": code, "attempts": attempts, "error": err}
    if code != 0:
        st.update(ok=False, failed="download")
        return st
    try:
        scode = int(shadow() or 0)
        st["shadow"] = {"exit": scode, "error": None}
    except SystemExit as e:  # the shadow runner refuses (e.g. a registered file changed) with sys.exit(message)
        scode = 1
        st["shadow"] = {"exit": 1, "error": str(e.code)}
    except Exception as e:  # noqa: BLE001
        scode = 1
        st["shadow"] = {"exit": 1, "error": f"{type(e).__name__}: {e}"}
        log(traceback.format_exc())
    st.update(ok=scode == 0, failed=None if scode == 0 else "shadow")
    return st


def main() -> int:
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"--- {datetime.now():%Y-%m-%d %H:%M:%S} daily_job: another run is in progress; nothing to do")
            return 0
        print(f"--- {datetime.now():%Y-%m-%d %H:%M:%S} daily_job")
        from scripts import shadow_day, update_fresh_data

        st = run(lambda: update_fresh_data.main([]), lambda: shadow_day.main([]))
        st["finished"] = datetime.now().isoformat(timespec="seconds")
        STATUS.write_text(json.dumps(st, indent=1))
        print(f"daily_job: {'OK' if st['ok'] else 'FAILED at ' + st['failed']}")
        return 0 if st["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
