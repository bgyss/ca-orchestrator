"""In-memory event bus for the mock runtime."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    topic: str
    payload: dict[str, str | float | int]


class InMemoryEventBus:
    def __init__(self) -> None:
        self._events: deque[Event] = deque()

    def publish(self, event: Event) -> None:
        self._events.append(event)

    def poll(self, topic: str, limit: int = 10) -> list[Event]:
        matched: list[Event] = []
        remaining: deque[Event] = deque()
        while self._events and len(matched) < limit:
            event = self._events.popleft()
            if event.topic == topic:
                matched.append(event)
            else:
                remaining.append(event)
        remaining.extend(self._events)
        self._events = remaining
        return matched
