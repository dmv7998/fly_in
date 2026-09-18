from __future__ import annotations
import heapq
from typing import Optional
from graph import Graph, Zone, ZoneType


class Pathfinder:

    def find_path(
            self, graph: Graph, start: Zone, end: Zone
    ) -> list[Zone]:
        """Find the shortest path from start to end using Dijkstra.

        Cost is based on the zone type of the destination zone.
        Blocked zones are never entered.
        Priority zones cost 1 turn but are preferred over normal zones
        when costs are equal (broken by zone type priority).

        Args:
            graph: The graph to search.
            start: The starting zone.
            end:   The destination zone.

        Returns:
            A list of Zone objects from start to end (inclusive).
            Returns an empty list if no path exists.
        """
        # heap entries: (cost, tiebreaker, zone_name)
        # tiebreaker: 0 for priority zones, 1 for others — so priority
        # zones are explored first when costs are equal
        heap: list[tuple[int, int, str]] = []
        heapq.heappush(heap, (0, 1, start.name))
        cost_so_far: dict[str, int] = {start.name: 0}
        came_from: dict[str, Optional[str]] = {start.name: None}
        while heap:
            current_cost, _, current_name = heapq.heappop(heap)
            current_zone = graph.zones[current_name]
            if current_zone == end:
                return self._reconstruct_path(came_from, graph, end)
            if current_cost > cost_so_far.get(current_name, float("inf")):
                continue

            for neighbor, _conn in graph.neighbors(current_zone):
                if neighbor.zone_type == ZoneType.BLOCKED:
                    continue

                new_cost = current_cost + neighbor.zone_type.move_cost()
                if new_cost < cost_so_far.get(neighbor.name, float("inf")):
                    cost_so_far[neighbor.name] = new_cost
                    came_from[neighbor.name] = current_name
                    if neighbor.zone_type == ZoneType.PRIORITY:
                        tiebreaker = 0
                    else:
                        tiebreaker = 1
                    heapq.heappush(heap, (new_cost, tiebreaker, neighbor.name))

        return []

    def _reconstruct_path(
            self,
            came_from: dict[str, Optional[str]],
            graph: Graph,
            end: Zone,
    ) -> list[Zone]:
        """Walk came_from backwards from end to start and reverse."""
        path: list[Zone] = []
        current: Optional[str] = end.name
        while current is not None:
            path.append(graph.zones[current])
            current = came_from[current]
        path.reverse()
        return path
