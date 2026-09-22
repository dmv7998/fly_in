"""Time-aware pathfinding over (zone, turn) states."""
from __future__ import annotations
import heapq
from typing import Optional, TypeAlias
from graph import Graph, ZoneType
from reservation import ReservationTable, Step

State: TypeAlias = tuple[str, int]  # (zone name, turn)


class Pathfinder:

    def find_timed_path(
            self, graph: Graph, table: ReservationTable
    ) -> list[Step]:
        """Find the earliest-arriving plan that respects the table.

        Dijkstra where the cost is the turn number. At each state a
        drone can wait, make a 1-turn move, or make a 2-turn move
        into a restricted zone. Ties prefer priority zones.

        Returns:
            One Step per turn from turn 1 until arrival.
        """
        start, end = graph.start, graph.end
        if start is None or end is None:
            raise RuntimeError("Graph has no start or end zone")
        horizon = table.last_turn + 2 * len(graph.zones) + 2

        # heap entry: (turn, penalty, zone name)
        heap: list[tuple[int, int, str]] = [(0, 0, start.name)]
        came_from: dict[State, tuple[Optional[State], list[Step]]] = {
            (start.name, 0): (None, [])
        }
        best: dict[State, int] = {(start.name, 0): 0}
        done: set[State] = set()

        while heap:
            turn, penalty, name = heapq.heappop(heap)
            state = (name, turn)
            if state in done:
                continue
            done.add(state)
            zone = graph.zones[name]
            if zone is end:
                return self._rebuild(came_from, state)
            if turn >= horizon:
                continue

            nxt = turn + 1
            if table.zone_free(zone, nxt):
                self._push(heap, came_from, best, state, (name, nxt),
                           penalty, [Step(nxt, zone, None)])

            for neighbor, conn in graph.neighbors(zone):
                kind = neighbor.zone_type
                if kind == ZoneType.BLOCKED or not table.link_free(conn, nxt):
                    continue
                cost = 0 if kind == ZoneType.PRIORITY else 1
                if kind == ZoneType.RESTRICTED:
                    arrive = nxt + 1
                    if (table.link_free(conn, arrive)
                            and table.zone_free(neighbor, arrive)):
                        steps = [Step(nxt, None, conn),
                                 Step(arrive, neighbor, conn)]
                        self._push(heap, came_from, best, state,
                                   (neighbor.name, arrive),
                                   penalty + cost, steps)
                    elif table.zone_free(neighbor, nxt):
                        self._push(heap, came_from, best, state,
                                   (neighbor.name, nxt), penalty + cost,
                                    [Step(nxt, neighbor, conn)])

        raise RuntimeError("No valid plan found for a drone")

    def _push(self, heap: list[tuple[int, int, str]],
              came_from: dict[State, tuple[Optional[State], list[Step]]],
              best: dict[State, int], prev: State, state: State,
              penalty: int, steps: list[Step]) -> None:
        
        """Queue state if this is the cheapest way found to reach it."""
        if penalty >= best.get(state, penalty + 1):
            return
        best[state] = penalty
        came_from[state] = (prev, steps)
        heapq.heappush(heap, (state[1], penalty, state[0]))

    def _rebuild(self, came_from: dict[State, tuple[Optional[State],
                                                    list[Step]]],
                state: State) -> list[Step]:
        """Walk back from the goal state and collect the steps."""
        chunks: list[list[Step]] = []
        current: Optional[State] = state
        while current is not None:
            prev, steps = came_from[current]
            chunks.append(steps)
            current = prev
        chunks.reverse()
        return [step for chunk in chunks for step in chunk]
