from __future__ import annotations
from drone import Drone
from graph import Graph, ZoneType
from scheduler import Move


COLORS: dict[str, str] = {
    "green":   "\033[92m",
    "red":     "\033[91m",
    "blue":    "\033[94m",
    "yellow":  "\033[93m",
    "cyan":    "\033[96m",
    "orange":  "\033[33m",
    "gray":    "\033[90m",
    "reset":   "\033[0m",
    "bold":    "\033[1m",
}

ZONE_TYPE_COLORS: dict[ZoneType, str] = {
    ZoneType.NORMAL:        COLORS["blue"],
    ZoneType.RESTRICTED:    COLORS["red"],
    ZoneType.PRIORITY:      COLORS["cyan"],
    ZoneType.BLOCKED:       COLORS["gray"]
}


def colorize(text: str, color: str) -> str:
    code = COLORS.get(color, "")
    return f"{code}{text}{COLORS['reset']}"


class Visualizer:

    def render_start(self, graph: Graph, nb_drones: int) -> None:
        """Print a summary of the map before the simulation starts."""
        print(colorize("=== FLY-IN SIMULATION ===", "bold"))
        print(f"Drones: {nb_drones}")
        print(f"Zones: {len(graph.zones)}")
        print(f"Start: {colorize(graph.start.name, 'green')}")   # type: ignore
        print(f"End: {colorize(graph.end.name, 'yellow')}")     # type: ignore
        print()
        print(colorize("--- Zone map ---", "bold"))

        for zone in graph.zones.values():
            type_color = ZONE_TYPE_COLORS.get(zone.zone_type, "")
            zone_label = f"{type_color}{zone.name}{COLORS['reset']}"
            print(
                f" {zone_label:<30} "
                f"type={zone.zone_type.value:<10} "
                f"max={zone.max_drones}"
            )
        print()
        print(colorize("--- Simulation ---", "bold"))

    def render_turn(
        self, turn: int, drones: list[Drone], moves: list[Move]
    ) -> None:
        """Print a colored summary of what happened this turn."""
        active = [d for d in drones if not d.has_arrived]
        delivered = sum(1 for d in drones if d.has_arrived)
        print(
            colorize(f"Turn {turn}", "bold") +
            f"  |  moved: {len(moves)}"
            f"  |  active: {len(active)}"
            f"  |  delivered: {delivered}"
        )

    def render_end(self, total_turns: int) -> None:
        """Print the final result."""
        print()
        print(colorize("=== COMPLETE ===", "bold"))
        print(f"All drones delivered in {colorize(str(total_turns), 'green')}"
              " turns")
