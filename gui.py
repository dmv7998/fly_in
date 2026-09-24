"""Graphical replay of a simulation using tkinter."""
from __future__ import annotations
import tkinter as tk
from typing import Optional
from drone import Drone
from graph import Connection, Graph, Zone, ZoneType


class GraphicalView:
    """Window that replays drone plans turn by turn.

    Controls: Space = pause/play, Right = next turn,
    Left = previous turn, R = restart.
    """
    WIDTH = 1200
    HEIGHT = 650
    MARGIN = 70
    RADIUS = 15
    TYPE_COLORS: dict[ZoneType, str] = {
        ZoneType.NORMAL: "steelblue",
        ZoneType.RESTRICTED: "firebrick",
        ZoneType.PRIORITY: "darkcyan",
        ZoneType.BLOCKED: "gray40",
    }

    def __init__(self, graph: Graph, drones: list[Drone],
                 delay_ms: int = 600) -> None:
        self.graph = graph
        self.drones = drones
        self.delay_ms = delay_ms
        self.total = max((d.arrival_turn for d in drones), default=0)
        self.turn = 0
        self.playing = True

        self.root = tk.Tk()
        self.root.title("Fly-in")
        self.canvas = tk.Canvas(self.root, width=self.WIDTH,
                                height=self.HEIGHT, bg="white")
        self.canvas.pack()
        self.root.bind("<space>", lambda _e: self._toggle())
        self.root.bind("<Right>", lambda _e: self._step(1))
        self.root.bind("<Left>", lambda _e: self._step(-1))
        self.root.bind("r", lambda _e: self._goto(0))

        self._draw_static()
        self._draw_turn()

    def run(self) -> None:
        """Start auto-play and open the window."""
        self.root.after(self.delay_ms, self._tick)
        self.root.mainloop()

    def _pos(self, zone: Zone) -> tuple[float, float]:
        """Map zone coordinates to canvas pixels (y axis points up)."""
        xs = [z.x for z in self.graph.zones.values()]
        ys = [z.y for z in self.graph.zones.values()]
        span_x = max(max(xs) - min(xs), 1)
        span_y = max(max(ys) - min(ys), 1)
        usable_w = self.WIDTH - 2 * self.MARGIN
        usable_h = self.HEIGHT - 2 * self.MARGIN - 60
        px = self.MARGIN + (zone.x - min(xs)) / span_x * usable_w
        py = self.MARGIN + 40 + (max(ys) - zone.y) / span_y * usable_h
        return px, py

    def _color(self, zone: Zone) -> str:
        """Use the map color if tkinter knows it, else a type color."""
        if zone.color is not None:
            try:
                self.root.winfo_rgb(zone.color)
                return zone.color
            except tk.TclError:
                pass
        return self.TYPE_COLORS[zone.zone_type]

    def _text_color(self, zone: Zone) -> str:
        """Black text on light zones, white text on dark ones."""
        red, green, blue = self.root.winfo_rgb(self._color(zone))
        brightness = (299 * red + 587 * green + 114 * blue) / 1000
        return "black" if brightness > 32768 else "white"

    def _draw_static(self) -> None:
        """Draw connections and zones once; they never change."""
        for conn in self.graph.connections:
            x1, y1 = self._pos(conn.zone_a)
            x2, y2 = self._pos(conn.zone_b)
            self.canvas.create_line(x1, y1, x2, y2, fill="gray70",
                                    width=1 + conn.max_link_capacity)
        r = self.RADIUS
        for zone in self.graph.zones.values():
            x, y = self._pos(zone)
            dash = (4, 2) if zone.zone_type == ZoneType.RESTRICTED else ()
            width = 3 if zone.is_start or zone.is_end else 1
            self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                    fill=self._color(zone), dash=dash,
                                    width=width)
            offset = r + 8 if zone.x % 2 == 0 else -(r + 8)
            self.canvas.create_text(
                x, y + offset, text=zone.name, font=("Helvetica", 7)
            )
        self.canvas.create_text(
            self.WIDTH / 2, self.HEIGHT - 15, font=("Helvetica", 9),
            text="Space: pause/play   Right/Left: step   R: restart   "
                 "dashed = restricted   red ring = zone full"
        )

    def _draw_turn(self) -> None:
        """Redraw everything that depends on the current turn."""
        self.canvas.delete("dynamic")
        counts: dict[str, int] = {}
        in_transit: list[tuple[Drone, Connection]] = []
        for drone in self.drones:
            zone, conn = self._where(drone)
            if zone is not None:
                counts[zone.name] = counts.get(zone.name, 0) + 1
            elif conn is not None:
                in_transit.append((drone, conn))

        r = self.RADIUS
        for name, count in counts.items():
            zone = self.graph.zones[name]
            x, y = self._pos(zone)
            full = (not (zone.is_start or zone.is_end)
                    and count >= zone.max_drones)
            if full:
                self.canvas.create_oval(x - r - 4, y - r - 4, x + r + 4,
                                        y + r + 4, outline="red",
                                        width=3, tags="dynamic")
            self.canvas.create_text(
                x, y, text=str(count), fill=self._text_color(zone),
                font=("Helvetica", 11, "bold"), tags="dynamic")

        for drone, conn in in_transit:
            x1, y1 = self._pos(conn.zone_a)
            x2, y2 = self._pos(conn.zone_b)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            self.canvas.create_oval(mx - 6, my - 6, mx + 6, my + 6,
                                    fill="orange", tags="dynamic")
            self.canvas.create_text(mx, my - 12, text=drone.name,
                                    font=("Helvetica", 7), tags="dynamic")

        delivered = sum(1 for d in self.drones if d.arrival_turn <= self.turn)
        self.canvas.create_text(
            self.MARGIN, 25, anchor="w", font=("Helvetica", 14, "bold"),
            tags="dynamic",
            text=f"Turn {self.turn}/{self.total}    "
                 f"delivered {delivered}/{len(self.drones)}"
                 + ("" if self.playing else "    (paused)"))
        moves = [m for d in self.drones
                 if (m := d.move_at(self.turn)) is not None]
        self.canvas.create_text(
            self.MARGIN, 50, anchor="w", width=self.WIDTH - 2 * self.MARGIN,
            font=("Courier", 8), tags="dynamic", text=" ".join(moves))

    def _where(self, drone: Drone) -> tuple[Optional[Zone],
                                            Optional[Connection]]:
        """Return (zone, None) or (None, connection) for this turn."""
        if self.turn >= drone.arrival_turn:
            return self.graph.end, None
        step = drone.step_at(self.turn)
        if step is None:
            return self.graph.start, None
        if step.zone is not None:
            return step.zone, None
        return None, step.connection

    def _tick(self) -> None:
        if self.playing and self.turn < self.total:
            self._goto(self.turn + 1)
        self.root.after(self.delay_ms, self._tick)

    def _toggle(self) -> None:
        self.playing = not self.playing
        self._draw_turn()

    def _step(self, delta: int) -> None:
        self.playing = False
        self._goto(self.turn + delta)

    def _goto(self, turn: int) -> None:
        self.turn = max(0, min(turn, self.total))
        self._draw_turn()
