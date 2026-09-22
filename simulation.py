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
        self.visualizer = Visualizer()

    def setup(self) -> None:
        """Plan drones one by one; each books its route in the table."""
        for i in range(1, self.nb_drones + 1):
            plan = self.pathfinder.find_timed_path(self.graph, self.table)
            self.table.reserve(plan)
            self.drones.append(Drone(i, plan))

    def run(self) -> int:
        """Print one line per turn. Returns the total number of turns."""
        total = max(d.arrival_turn for d in self.drones)
        for turn in range(1, total + 1):
            moves = [m for d in self.drones
                     if (m := d.move_at(turn)) is not None]
            print(" ".join(moves))
            delivered = sum(1 for d in self.drones if d.arrival_turn <= turn)
            self.visualizer.render_turn(turn, len(moves), delivered,
                                        self.nb_drones)
        self.visualizer.render_end(total)
        return total
