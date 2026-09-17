from __future__ import annotations
from drone import Drone
from graph import Graph, Zone
from pathfinder import Pathfinder
from scheduler import Scheduler, Move
from visualizer import Visualizer


class Simulation:

    def __init__(self, graph: Graph, nb_drones: int) -> None:
        self.graph = graph
        self.nb_drones = nb_drones
        self.drones: list[Drone] = []
        self.pathfinder = Pathfinder()
        self.scheduler = Scheduler()
        self.visualizer = Visualizer()
        self.turn: int = 0

    def setup(self) -> None:
        """Create drones and assign each one a path."""
        if self.graph.start is None or self.graph.end is None:
            raise RuntimeError("Graph has no start/end zone")

        start = self.graph.start
        end = self.graph.end
        for i in range(1, self.nb_drones + 1):
            drone = Drone(i, start)
            path = self.pathfinder.find_path(self.graph, start, end)
            if not path:
                raise RuntimeError(
                    f"No path found from '{start.name}' to '{end.name}'"
                )
            drone.set_path(path)
            self.drones.append(drone)

        start.current_drones = self.nb_drones

    def run(self) -> int:
        """Run the simulation until all drones are delivered.

        Returns the total number of turns taken.
        """
        self.visualizer.render_start(self.graph, self.nb_drones)
        while not self._all_delivered():
            self.turn += 1
            moves = self.scheduler.plan_turn(self.drones, self.graph)
            self._print_turn(moves)
            self.visualizer.render_turn(self.turn, self.drones, moves)

            if not moves:
                raise RuntimeError(
                    f"Deadlock detected on turn {self.turn} — "
                    f"no drone could move"
                )
        self.visualizer.render_end(self.turn)
        return self.turn

    def _all_delivered(self) -> bool:
        return all(d.has_arrived for d in self.drones)

    def _print_turn(self, moves: list[Move]) -> None:
        """Print the turn output in the required format.

        Format: D<ID>-<zone> for normal moves,
                D<ID>-<connection_name> for in-transit moves.
        Each turn is one line, movements space-separated.
        """
        parts: list[str] = []
        for move in moves:
            if move.destination is None:
                continue
            drone = move.drone
            if move.is_transit_completion:
                parts.append(f"{drone.name}-{move.destination.name}")
            elif (
                move.connection is not None
                and move.destination.zone_type.value == "restricted"
            ):
                conn = move.connection
                conn_name = f"{conn.zone_a.name}-{conn.zone_b.name}"
                parts.append(f"{drone.name}-{conn_name}")
            else:
                parts.append(f"{drone.name}-{move.destination.name}")
        if parts:
            print("".join(parts))
