"""Plan every drone, then replay the plans turn by turn."""
from __future__ import annotations
from drone import Drone
from graph import Graph
from pathfinder import Pathfinder
from visualizer import Visualizer
from reservation import ReservationTable


class Simulation:

    def __init__(self, graph: Graph, nb_drones: int) -> None:
        self.graph = graph
        self.nb_drones = nb_drones
        self.drones: list[Drone] = []
        self.pathfinder = Pathfinder()
        self.table = ReservationTable()
        self.visualizer = Visualizer(graph)

    def setup(self) -> None:
        """Plan drones one by one; each books its route in the table."""
        start, end = self.graph.start, self.graph.end
        if start is None or end is None:
            raise RuntimeError("Graph has no start or end zone")
        if not self.graph.is_reachable(start, end):
            raise RuntimeError(
                f"No path from '{start.name}' to '{end.name}': "
                f"the graph is disconnected or the way is blocked")

        for i in range(1, self.nb_drones + 1):
            plan = self.pathfinder.find_timed_path(self.graph, self.table)
            self.table.reserve(plan)
            self.drones.append(Drone(i, plan))

    def run(self, capacity_info:bool = False) -> int:
        """Print one line per turn. Returns the total number of turns."""
        self.visualizer.render_start(self.nb_drones)
        total = max(d.arrival_turn for d in self.drones)
        for turn in range(1, total + 1):
            moves = [m for d in self.drones
                     if (m := d.move_at(turn)) is not None]
            print(" ".join(moves))
            delivered = sum(1 for d in self.drones if d.arrival_turn <= turn)
            self.visualizer.render_turn(turn, moves, delivered, self.nb_drones)
            if capacity_info:
                self._print_capacity(turn)
        self.visualizer.render_end(total)
        return total

    def _print_capacity(self, turn:int) ->None:
        parts = []
        for zone in self.graph.zones.values():
            used = self.table.zone_count(zone, turn)
            if used > 0:
                parts.append(f"Zone {zone.name}: "
                             f"{used}/{zone.max_drones} drones")
        for conn in self.graph.connections:
                    used = self.table.link_count(conn, turn)
                    if used > 0:
                        parts.append(f"Connection {conn.name}: "
                                     f"{used}/{conn.max_link_capacity}"
                                     " capacity used")
        print (" "+", ".join(parts))