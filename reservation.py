"""Reservation table: who is where at which turn."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from graph import Connection, Zone


@dataclass(frozen=True)
class Step:
    """Where a drone is at the END of one turn.

    - zone set, connection None     -> waited in zone
    - zone set, connection set      -> moved into zone over connection
    - zone None, connection set     -> in transit toward a restricted zone
    """
    turn: int
    zone: Optional[Zone]
    connection: Optional[Connection]


class ReservationTable:
    """Counts zone and link usage per turn for all planned drones."""

    def __init__(self) -> None:
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[str, int], int] = {}
        self.last_turn: int = 0

    def zone_free(self, zone: Zone, turn: int) -> bool:
        """True if one more drone can be in zone at the end of turn."""
        if zone.is_start or zone.is_end:
            return True
        return self._zones.get((zone.name, turn), 0) < zone.max_drones

    def link_free(self, conn: Connection, turn: int) -> bool:
        """True if one more drone can use conn during turn."""
        used = self._links.get((conn.name, turn), 0)
        return used < conn.max_link_capacity

    def zone_count(self, zone:Zone, turn:int) -> int:
        return self._zones.get((zone.name, turn), 0)

    def link_count(self, conn:Connection, turn:int) -> int:
            return self._links.get((conn.name, turn), 0)

    def reserve(self, plan: list[Step]) -> None:
        """Book every zone and link a plan uses."""
        for step in plan:
            if step.connection is not None:
                key = (step.connection.name, step.turn)
                self._links[key] = self._links.get(key, 0) + 1
            zone = step.zone
            if zone is not None and not (zone.is_start or zone.is_end):
                key = (zone.name, step.turn)
                self._zones[key] = self._zones.get(key, 0) + 1
            self.last_turn = max(self.last_turn, step.turn)
