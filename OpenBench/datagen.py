import time
from datetime import datetime, timezone
from threading import Lock

from django.core.cache import cache


WINDOW = 600
BUCKET = 15
MIN_SPAN = 60
_lock = Lock()


def samples(test):
    return cache.get(f'datagen:{test.pk}', [])


def clear_samples(test):
    with _lock:
        cache.delete(f'datagen:{test.pk}')


def record_sample(test):
    # Django's default in-memory cache is process-local. Serialize read/modify/write
    # and ignore older totals if concurrent requests finish out of order.
    with _lock:
        now = int(time.time())
        history = samples(test)
        if history and history[-1][1] >= test.games:
            return
        # Keep only the latest cumulative total per bucket across all workers.
        history = [
            (stamp, games) for stamp, games in history
            if now - WINDOW <= stamp and stamp // BUCKET < now // BUCKET
        ]
        history.append((now, test.games))
        cache.set(f'datagen:{test.pk}', history, timeout=WINDOW)


def estimate(test):
    if test.finished or test.deleted or test.games >= test.max_games:
        return None

    history = samples(test)
    if not history:
        return None
    start, initial = history[0]
    end, total = history[-1]
    if end - start < MIN_SPAN or total <= initial:
        return None

    rate = (total - initial) / (end - start)
    # Anchor the prediction to the last report so refreshing doesn't move the ETA.
    finish = end + (test.max_games - total) / rate
    expires = min(end + WINDOW, int(finish) + 60)
    if time.time() >= expires:
        return None

    try:
        eta = datetime.fromtimestamp(finish, timezone.utc)
    except (OverflowError, OSError, ValueError):
        # A very large target at a low rate can exceed the calendar range.
        return None
    return f'{rate * 3600:,.0f} games/h · ETA {eta:%d %b %H:%M} UTC', expires
