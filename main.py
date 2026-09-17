from __future__ import annotations
import sys
from parser import Parser, ParseError
from simulation import Simulation


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python main.py <map_file>")
        sys.exit(1)

    filepath = sys.argv[1]

    try:
        parser = Parser()
        graph, nb_drones = parser.parse(filepath)
    except ParseError as e:
        print(f"Parse error: {e}")
        sys.exit(1)

    try:
        sim = Simulation(graph, nb_drones)
        sim.setup()
        sim.run()
    except RuntimeError as e:
        print(f"Simulation error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
