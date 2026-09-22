"""A drone and its planned route."""
from __future__ import annotations
from typing import Optional
from reservation import Step


class Drone:

    def __init__(self, drone_id: int, plan: list[Step]) -> None:
        self.drone_id = drone_id
        self.plan = plan
        self._by_turn: dict[int, Step] = {s.turn: s for s in plan}

    @property
    def name(self) -> str:
        return f"D{self.drone_id}"

    @property
    def arrival_turn(self) -> int:
        return self.plan[-1].turn if self.plan else 0

    def move_at(self, turn: int) -> Optional[str]:
        """Return this drone's output token for a turn, or None if idle."""
        step = self._by_turn.get(turn)
        if step is None or step.connection is None:
            return None
        if step.zone is None:
            return f"{self.name}-{step.connection.name}"
        return f"{self.name}-{step.zone.name}"

    def step_at(self, turn: int) -> Optional[Step]:
        """Return the planned step for a turn, or None if not planned."""
        return self._by_turn.get(turn)
