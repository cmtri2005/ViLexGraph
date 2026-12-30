"""The ranked candidate every retrieval module exchanges."""
from __future__ import annotations

from dataclasses import dataclass, field

RRF_K = 60              # standard reciprocal-rank offset


@dataclass(frozen=True, slots=True)
class Hit:
    """One candidate, with each signal that put it there kept apart."""

    unit_id: str
    signals: dict[str, float] = field(default_factory=dict)

    @property
    def score(self) -> float:
        return sum(self.signals.values())
