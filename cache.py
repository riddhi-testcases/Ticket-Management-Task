import time
from typing import Any, Optional

from config import get_settings


_cache: dict[str, tuple[float, Any]] = {}
_ttl_seconds = get_settings().cache_ttl_seconds


def clear_expired_cache_entries() -> None:
    now = time.time()
    expired_keys = [key for key, (expires_at, _value) in _cache.items() if expires_at <= now]
    for key in expired_keys:
        del _cache[key]


def get_cached_tickets(user_id: int) -> Optional[list[dict]]:
    clear_expired_cache_entries()
    entry = _cache.get(f"tickets:user:{user_id}")
    return entry[1] if entry is not None else None


def set_cached_tickets(user_id: int, tickets: list[dict]) -> None:
    _cache[f"tickets:user:{user_id}"] = (time.time() + _ttl_seconds, tickets)


def invalidate_user_ticket_cache(user_id: int) -> None:
    _cache.pop(f"tickets:user:{user_id}", None)
