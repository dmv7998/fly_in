from __future__ import annotations
import re
from typing import Optional
from graph import Connection, Graph, Zone, ZoneType


class ParseError(Exception):
    pass


class Parser:

    def parse(self, filepath: str) -> tuple[Graph, int]:
        """Parse a map file and return (Graph, nb_drones)."""
        graph = Graph()
        nb_drones: Optional[int] = None
        seen_connections: set[frozenset[str]] = set()

        try:
            with open(filepath) as f:
                lines = f.readlines()
        except OSError as e:
            raise ParseError(f"Cannot open file '{filepath}': {e}")

        for line_num, raw_line in enumerate(lines, start=1):
            line = raw_line.strip()

            if not line or line.startswith("#"):
                continue

            try:
                if line.startswith("nb_drones:"):
                    nb_drones = self._parse_nb_drones(line)

                elif line.startswith("connection:"):
                    self._parse_connection(line, graph, seen_connections)

                elif line.startswith(("start_hub:", "end_hub:", "hub:")):
                    self._parse_zone(line, graph)

                else:
                    raise ParseError(f"unrecognized syntax: '{line}'")

            except ParseError as e:
                raise ParseError(f"Line {line_num}: {e}") from e

        if nb_drones is None:
            raise ParseError("Missing 'nb_drones' declaration")
        if graph.start is None:
            raise ParseError("Missing 'start_hub' zone")
        if graph.end is None:
            raise ParseError("Missing 'end_hub' zone")

        return graph, nb_drones

    def _parse_nb_drones(self, line: str) -> int:
        value = line.split(":", 1)[1].strip()
        if not value.isdigit() or int(value) < 1:
            raise ParseError(
                f"'nb_drones' must be a positive integer, got '{value}'"
                )
        return int(value)

    def _parse_zone(self, line: str, graph: Graph) -> None:
        is_start = line.startswith("start_hub:")
        is_end = line.startswith("end_hub:")
        prefix = "start_hub:" if is_start else "end_hub:" if is_end else "hub:"

        rest, meta = self._split_metadata(line[len(prefix):].strip())
        tokens = rest.split()
        if len(tokens) != 3:
            raise ParseError(f"expected '<name> <x> <y>', got '{rest}'")

        name, x_str, y_str = tokens
        if "-" in name:
            raise ParseError(f"zone name '{name}' must not contain dashes")
        if graph.get_zone(name):
            raise ParseError(f"duplicate zone name '{name}'")

        try:
            x, y = int(x_str), int(y_str)
        except ValueError:
            raise ParseError(
                f"coordinates must be integers, got '{x_str} {y_str}'"
                )

        zone_type, color, max_drones = self._parse_zone_meta(meta)
        if (is_start or is_end) and max_drones == 1:
            max_drones = 999

        graph.add_zone(Zone(
                name, x, y, zone_type, max_drones, color, is_start, is_end
                ))

    def _parse_connection(
        self, line: str, graph: Graph, seen: set[frozenset[str]]
    ) -> None:
        rest, meta = self._split_metadata(line[len("connection:"):].strip())

        if "-" not in rest:
            raise ParseError(f"expected '<zone1>-<zone2>', got '{rest}'")

        name_a, name_b = rest.split("-", 1)
        name_a, name_b = name_a.strip(), name_b.strip()

        if name_a == name_b:
            raise ParseError(f"zone '{name_a}' cannot connect to itself")

        pair: frozenset[str] = frozenset({name_a, name_b})
        if pair in seen:
            raise ParseError(f"duplicate connection '{name_a}-{name_b}'")
        seen.add(pair)

        zone_a, zone_b = graph.get_zone(name_a), graph.get_zone(name_b)
        if zone_a is None:
            raise ParseError(f"unknown zone '{name_a}'")
        if zone_b is None:
            raise ParseError(f"unknown zone '{name_b}'")

        capacity = 1
        if meta:
            if not meta.startswith("max_link_capacity="):
                raise ParseError(f"unknown connection metadata '{meta}'")
            capacity = self._parse_positive_int(
                meta.split("=", 1)[1], "max_link_capacity")

        graph.add_connection(Connection(zone_a, zone_b, capacity))

    def _parse_zone_meta(
        self, meta: str
    ) -> tuple[ZoneType, Optional[str], int]:
        zone_type, color, max_drones = ZoneType.NORMAL, None, 1
        valid_types = {zt.value for zt in ZoneType}

        for tag in meta.split():
            if tag.startswith("zone="):
                value = tag[5:]
                if value not in valid_types:
                    raise ParseError(f"invalid zone type '{value}'")
                zone_type = ZoneType(value)
            elif tag.startswith("color="):
                color = tag[6:]
            elif tag.startswith("max_drones="):
                max_drones = self._parse_positive_int(tag[11:], "max_drones")
            else:
                raise ParseError(f"unknown metadata tag '{tag}'")

        return zone_type, color, max_drones

    def _split_metadata(self, text: str) -> tuple[str, str]:
        """Split 'name x y [meta]' into ('name x y', 'meta content')."""
        match = re.search(r"\[(.+)\]", text)
        if not match:
            return text.strip(), ""
        return text[:match.start()].strip(), match.group(1).strip()

    def _parse_positive_int(
        self, value: str, field: str
    ) -> int:
        if not value.isdigit() or int(value) < 1:
            raise ParseError(
                f"'{field}' must be a positive integer, got '{value}'"
                )
        return int(value)
