from __future__ import annotations
from enum import Enum
from typing import Optional


class ZoneType(Enum):
    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"

    def move_cost(self) -> int:
        """Return the number of turns it costs to enter this zone."""
        if self == ZoneType.RESTRICTED:
            return 2
        return 1


class Zone:
    def __init__(
            self,
            name: str,
            x: int,
            y: int,
            zone_type: ZoneType = ZoneType.NORMAL,
            max_drones: int = 1,
            color: Optional[str] = None,
            is_start: bool = False,
            is_end: bool = False,
    ) -> None:
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.max_drones = max_drones
        self.color = color
        self.is_start = is_start
        self.is_end = is_end
        self.current_drones: int = 0

    def has_capacity(self) -> bool:
        """Return True if another drone can enter this zone."""
        if self.is_start or self.is_end:
            return True
        return self.current_drones < self.max_drones

    def __repr__(self) -> str:
        return f"Zone({self.name}, {self.zone_type.value})"


class Connection:
    def __init__(
            self,
            zone_a: Zone,
            zone_b: Zone,
            max_link_capacity: int = 1
    ):
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

    def other(self, zone: Zone) -> Zone:
        """Return the zone on the opposite end of this connection."""
        if zone == self.zone_a:
            return self.zone_b
        return self.zone_a

    @property
    def name(self) -> str:
        return f"{self.zone_a.name}-{self.zone_b.name}"


class Graph:
    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._allcon: dict[str, list[Connection]] = {}
        self.start: Optional[Zone] = None
        self.end: Optional[Zone] = None

    def add_zone(self, zone: Zone) -> None:
        """Register a zone and remember it as start/end if flagged."""
        self.zones[zone.name] = zone
        self._allcon[zone.name] = []
        if zone.is_start:
            self.start = zone
        if zone.is_end:
            self.end = zone

    def add_connection(self, connection: Connection) -> None:
        """Register a connection between two existing zones."""
        self.connections.append(connection)
        self._allcon[connection.zone_a.name].append(connection)
        self._allcon[connection.zone_b.name].append(connection)

    def neighbors(self, zone: Zone) -> list[tuple[Zone, Connection]]:
        """Return (neighbor_zone, connection) pairs for a given zone."""
        result = []
        for conn in self._allcon[zone.name]:
            result.append((conn.other(zone), conn))
        return result

    def get_zone(self, name: str) -> Optional[Zone]:
        return self.zones.get(name)

    def is_reachable(self, start: Zone, end: Zone) -> bool:
        """True if end can be reached from start without blocked zones."""
        seen = {start.name}
        stack = [start]
        while stack:
            zone = stack.pop()
            if zone is end:
                return True
            for neighbor, _conn in self.neighbors(zone):
                if (neighbor.name not in seen
                        and neighbor.zone_type != ZoneType.BLOCKED):
                    seen.add(neighbor.name)
                    stack.append(neighbor)
        return False
