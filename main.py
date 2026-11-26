#!/usr/bin/env python3
from __future__ import annotations
import sys
from parser import Parser, ParseError
from simulation import Simulation


def main() -> None:
    args = sys.argv[1:]
    use_gui = "--gui" in args
    capacity_info = "--capacity-info" in args
    files = [a for a in args if a not in ("--gui", "--capacity-info")]

    if len(files) != 1:
        print("Usage: python3 main.py <map_file> [--gui]")
        sys.exit(1)

    filepath = files[0]

    try:
        parser = Parser()
        graph, nb_drones = parser.parse(filepath)
    except ParseError as e:
        print(f"Parse error: {e}")
        sys.exit(1)

    try:
        sim = Simulation(graph, nb_drones)
        sim.setup()
        sim.run(capacity_info)
    except RuntimeError as e:
        print(f"Simulation error: {e}")
        sys.exit(1)

    if use_gui:
        from gui import GraphicalView
        GraphicalView(graph, sim.drones).run()


if __name__ == "__main__":
    main()
