from __future__ import annotations
from graph import Graph, ZoneType, Zone


COLORS: dict[str, str] = {
    "reset":   "\033[0m",
    "bold":    "\033[1m",
}


# ANSI codes for the color names the map files use
MAP_COLORS: dict[str, str] = {
    "black":   "\033[38;5;244m",
    "blue":    "\033[94m",
    "brown":   "\033[38;5;94m",
    "crimson": "\033[38;5;161m",
    "cyan":    "\033[96m",
    "darkred": "\033[38;5;88m",
    "gold":    "\033[38;5;220m",
    "gray":    "\033[90m",
    "green":   "\033[92m",
    "lime":    "\033[38;5;118m",
    "magenta": "\033[95m",
    "maroon":  "\033[38;5;52m",
    "orange":  "\033[38;5;208m",
    "purple":  "\033[38;5;93m",
    "red":     "\033[91m",
    "violet":  "\033[38;5;177m",
    "yellow":  "\033[93m",
}


# fallback when a zone has no color, or one this terminal has no code for
ZONE_TYPE_COLORS: dict[ZoneType, str] = {
    ZoneType.NORMAL:        MAP_COLORS["blue"],
    ZoneType.RESTRICTED:    MAP_COLORS["red"],
    ZoneType.PRIORITY:      MAP_COLORS["cyan"],
    ZoneType.BLOCKED:       MAP_COLORS["gray"]
}


def colorize(text: str, color: str) -> str:
    """Wrap text in an ANSI code taken from COLORS or MAP_COLORS."""
    code = COLORS.get(color) or MAP_COLORS.get(color, "")
    return f"{code}{text}{COLORS['reset']}"


class Visualizer:

    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def zone_color(self, zone: Zone) -> str:
        """The zone's own color if known, else a color for its type."""
        if zone.color is not None and zone.color in MAP_COLORS:
            return MAP_COLORS[zone.color]
        return ZONE_TYPE_COLORS[zone.zone_type]

    def paint(self, zone: Zone, text: str) -> str:
        return f"{self.zone_color(zone)}{text}{COLORS['reset']}"

    def render_start(self, nb_drones: int) -> None:
        graph = self.graph
        print(colorize("=== FLY-IN SIMULATION ===", "bold"))
        print(f"Drones: {nb_drones}")
        print(f"Zones: {len(graph.zones)}")
        if graph.start is not None:
            print(f"Start: {self.paint(graph.start, graph.start.name)}")
        if graph.end is not None:
            print(f"End: {self.paint(graph.end, graph.end.name)}")
        print()
        print(colorize("--- Zone map ---", "bold"))
        for zone in graph.zones.values():
            label = self.paint(zone, zone.name)
            padding = " " * max(0, 22 - len(zone.name))
            limit = ("unlimited" if zone.is_start or zone.is_end
                     else zone.max_drones)
            print(f" {label}{padding} "
                  f"type={zone.zone_type.value:<10} "
                  f"max={limit}")
        print()
        print(colorize("--- Simulation ---", "bold"))

    def render_turn(self, turn: int, moves: list[str], delivered: int,
                    total: int) -> None:
        """One colored line per turn."""
        painted = " ".join(self._paint_move(m) for m in moves)
        print(colorize(f"Turn {turn:>3}", "bold")
              + f" moved: {len(moves):>3}"
              + f" active: {total - delivered:>3}"
              + f" delivered: {delivered:>3} | {painted}")

    def _paint_move(self, move: str) -> str:
        """Color a 'D1-zone' token by the zone it enters."""
        target = move.split("-", 1)[1]
        zone = self.graph.zones.get(target)
        if zone is not None:
            return self.paint(zone, move)
        return colorize(move, "orange")

    def render_end(self, total_turns: int) -> None:
        """Print the final result."""
        print()
        print(colorize("=== COMPLETE ===", "bold"))
        print(f"All drones delivered in {colorize(str(total_turns), 'green')}"
              " turns")
