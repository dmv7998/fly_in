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