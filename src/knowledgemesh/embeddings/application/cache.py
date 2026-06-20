import time
from collections import OrderedDict
from dataclasses import dataclass


@dataclass(slots=True)
class CacheEntry:
    value: list[float]
    expires_at: float


class EmbeddingCache:
    def __init__(self, max_entries: int, ttl_seconds: int) -> None:
        self._max_entries = max_entries
        self._ttl_seconds = ttl_seconds
        self._entries: OrderedDict[str, CacheEntry] = OrderedDict()

    def get(self, key: str) -> list[float] | None:
        entry = self._entries.get(key)
        if entry is None:
            return None

        now = time.monotonic()
        if entry.expires_at <= now:
            self._entries.pop(key, None)
            return None

        self._entries.move_to_end(key)
        return list(entry.value)

    def set(self, key: str, value: list[float]) -> None:
        if self._max_entries <= 0:
            return

        self._entries[key] = CacheEntry(
            value=list(value),
            expires_at=time.monotonic() + self._ttl_seconds,
        )
        self._entries.move_to_end(key)

        while len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)

    def clear(self) -> None:
        self._entries.clear()
