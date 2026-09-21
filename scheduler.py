from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from drone import Drone
from graph import Connection, Graph, Zone, ZoneType


@dataclass
class Move:
    """Represents a drone's action this turn"""
    drone: Drone
    destination: Optional[Zone] = None
    connection: Optional[Connection] = None
    is_transit_completion: bool = False


class Scheduler:

    def plan_turn(
        self, drones: list[Drone], graph: Graph
    ) -> list[Move]:
        """Plan and commit one simulation turn.

        Returns the list of moves that actually happened this turn
        (waiting drones are excluded).
        """
        moves = self._compute_intended_moves(drones, graph)
        moves = self._resolve_conflicts(moves)
        self._commit(moves)
        return [m for m in moves if m.destination is not None]

    def _compute_intended_moves(
        self, drones: list[Drone], graph: Graph
    ) -> list[Move]:
        moves: list[Move] = []

        for drone in drones:
            if drone.has_arrived:
                continue
            moves.append(self._intended_move(drone, graph))
        return moves

    def _intended_move(self, drone: Drone, graph: Graph) -> Move:
        """Compute what a single drone wants to do this turn."""
        if drone.is_in_transit:
            return Move(
                drone=drone,
                destination=drone.transit_destination,
                connection=drone.transit_connection,
                is_transit_completion=True,
            )
        next_zone = drone.next_zone
        if next_zone is None:
            return Move(drone=drone)
        conn = self._find_connection(drone.current_zone, next_zone, graph)
        if conn is None:
            return Move(drone=drone)
        return Move(
            drone=drone,
            destination=next_zone,
            connection=conn,
        )

    def _find_connection(
        self, zone_a: Zone, zone_b: Zone, graph: Graph
    ) -> Optional[Connection]:
        for neighbor, conn in graph.neighbors(zone_a):
            if neighbor == zone_b:
                return conn
        return None

    def _resolve_conflicts(self, moves: list[Move]) -> list[Move]:
        """Iteratively mark moves as waiting until no capacity is exceeded.

        Transit completions (turn 2 of restricted moves) are never blocked —
        the spec says the drone MUST arrive.
        """
        changed = True
        while changed:
            changed = False
            zone_arrivals = self._count_arrivals(moves)
            conn_usage = self._count_connection_usage(moves)
            for move in moves:
                if move.destination is None:
                    continue
                if move.is_transit_completion:
                    continue
                zone_arrivals = self._count_arrivals(moves)
                conn_usage = self._count_connection_usage(moves)
                blocked = False

                dest = move.destination
                if not (dest.is_start or dest.is_end):
                    leaving = sum(
                        1 for m in moves
                        if m.destination is not None
                        and m.drone.current_zone == dest
                        and m.drone != move.drone
                    )
                    occupancy_after = (
                        dest.current_drones
                        - leaving
                        + zone_arrivals[dest.name]
                    )
                    if occupancy_after > dest.max_drones:
                        blocked = True

                if move.connection and not move.is_transit_completion:
                    if conn_usage[
                        id(move.connection)
                    ] > move.connection.max_link_capacity:
                        blocked = True

                if blocked:
                    move.destination = None
                    move.connection = None
                    changed = True

        return moves

    def _count_arrivals(self, moves: list[Move]) -> dict[str, int]:
        """Count how many drones are arriving at each zone this turn."""
        arrivals: dict[str, int] = {}
        for move in moves:
            if move.destination is not None:
                name = move.destination.name
                arrivals[name] = arrivals.get(name, 0) + 1
        return arrivals

    def _count_connection_usage(self, moves: list[Move]) -> dict[int, int]:
        """Count drones using each connection this turn (by object id)."""
        usage: dict[int, int] = {}
        for move in moves:
            if move.connection is not None:
                key = id(move.connection)
                usage[key] = usage.get(key, 0) + 1
        return usage

    def _commit(self, moves: list[Move]) -> None:
        """Apply all resolved moves to drone and zone state."""
        for move in moves:
            if move.destination is None:
                continue
            drone = move.drone
            dest = move.destination
            if not drone.is_in_transit:
                drone.current_zone.current_drones -= 1
            dest.current_drones += 1
            if move.connection is not None:
                if move.is_transit_completion:
                    move.connection.current_usage -= 1
                else:
                    if dest.zone_type == ZoneType.RESTRICTED:
                        move.connection.current_usage += 1
                        dest.current_drones -= 1
                        drone.begin_transit(move.connection, dest)
                        continue

            if move.is_transit_completion:
                drone.complete_transit()
            else:
                drone.advance()
            if drone.current_zone.is_end:
                drone.mark_delivered()
