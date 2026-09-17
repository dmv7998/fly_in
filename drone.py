from __future__ import annotations
from enum import Enum
from typing import Optional
from graph import Zone, Connection


class DroneState(Enum):
    WAITING = "waiting"
    MOVING = "moving"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"


class Drone:

    def __init__(self, drone_id: int, start: Zone) -> None:
        self.drone_id = drone_id
        self.current_zone: Zone = start
        self.state: DroneState = DroneState.WAITING
        self.path: list[Zone] = []
        self.path_index: int = 0
        self.transit_connection: Optional[Connection] = None
        self.transit_destination: Optional[Zone] = None
        self.transit_turns_left: int = 0

    @property
    def name(self) -> str:
        return f"D{self.drone_id}"

    @property
    def next_zone(self) -> Optional[Zone]:
        """The next zone in the planned path, or None if at the end."""
        if self.path_index + 1 < len(self.path):
            return self.path[self.path_index + 1]
        return None

    @property
    def has_arrived(self) -> bool:
        return self.state == DroneState.DELIVERED

    @property
    def is_in_transit(self) -> bool:
        return self.state == DroneState.IN_TRANSIT

    def set_path(self, path: list[Zone]) -> None:
        """Assign a planned path. Path includes the start zone."""
        self.path = path
        self.path_index = 0

    def advance(self) -> None:
        """Move drone to the next zone in its path (normal 1-turn move)."""
        if self.next_zone is None:
            return
        self.current_zone = self.next_zone
        self.path_index += 1
        self.state = DroneState.WAITING

    def begin_transit(self, connection: Connection, destination: Zone) -> None:
        """Start a 2-turn move toward a restricted zone.

        Turn 1: drone occupies the connection, not yet at destination.
        Turn 2: drone must complete the move to destination.
        """
        self.state = DroneState.IN_TRANSIT
        self.transit_connection = connection
        self.transit_destination = destination
        self.transit_turns_left = 1

    def complete_transit(self) -> None:
        """Finish the second turn of a restricted zone move."""
        if self.transit_destination is None:
            return
        self.current_zone = self.transit_destination
        self.path_index += 1
        self.state = DroneState.WAITING
        self.transit_connection = None
        self.transit_destination = None
        self.transit_turns_left = 0

    def mark_delivered(self) -> None:
        self.state = DroneState.DELIVERED

    def __repr__(self) -> str:
        return (
            f"Drone({self.name}, zone={self.current_zone.name}, "
            f"state={self.state.value})"
        )
