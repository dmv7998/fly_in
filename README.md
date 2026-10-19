*This project has been created as part of the 42 curriculum by dmavrovo.*
 
# Fly-in
 
## Description
 
Fly-in is a drone routing simulator. Given a map file describing a network of
zones and the connections between them, the program routes a fleet of drones
from the start zone to the end zone in the fewest possible simulation turns,
while respecting every movement and capacity rule.
 
The simulator handles:
 
- **Zone types** — `normal` (1 turn), `restricted` (2 turns), `priority`
  (1 turn, preferred in pathfinding) and `blocked` (impassable).
- **Zone capacity** — `max_drones` limits how many drones may occupy a zone at
  the same time. Start and end zones are exempt.
- **Connection capacity** — `max_link_capacity` limits how many drones may
  traverse the same connection in the same turn.
- **Simultaneous movement** — drones move in parallel whenever the capacity
  rules allow it.
- **Strategic waiting** — a drone holds its position when moving would break a
  rule or delay it further.
- **Multi-path distribution** — drones spread across alternative routes
  automatically when a route is congested.
Each simulation turn produces one line listing that turn's movements, in the
format the subject requires. In the terminal, each of these lines is followed
by a colored summary line (see *Visual representation*).
 
## Instructions
 
### Requirements
 
- Python 3.10 or later
- `tkinter` for the graphical interface (part of the standard library; on some
  Linux systems it is packaged separately as `python3-tk`)
- `venv` for `make install` (on Debian/Ubuntu: `python3-venv`)
Check tkinter with:
 
```bash
python3 -c "import tkinter; print('ok')"
```
 
If tkinter is missing, or there is no display to open a window on, `--gui`
prints a clear error instead of crashing.
 
The simulator itself has no third-party dependencies. `flake8` and `mypy` are
only needed for linting.
 
### Install
 
```bash
make install
```
 
This creates a virtual environment in `.venv` (on the first run only) and
installs `flake8` and `mypy` into it. The lint targets use the tools from
`.venv`; running the simulator does not need it.
 
### Run
 
```bash
make run MAP=maps/easy/01_linear_path.txt
```
 
### Run with the graphical interface
 
```bash
make gui MAP=maps/hard/01_maze_nightmare.txt
```
 
### Other targets
 
| Target | What it does |
| --- | --- |
| `make lint` | Runs `flake8` and `mypy` (from `.venv`) with the required flags |
| `make lint-strict` | Runs `flake8` and `mypy --strict` (from `.venv`) |
| `make debug MAP=...` | Runs the program under `pdb` |
| `make clean` | Removes `__pycache__`, `.mypy_cache` and `*.pyc`, leaving `.venv` |
 
## Usage example
 
Input (`maps/easy/01_linear_path.txt`):
 
```
# Easy Level 1: Simple linear path
nb_drones: 2
 
start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]
 
connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```
 
Output (the movement lines, one per turn):
 
```
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```
 
In the terminal, the movement lines appear between a map summary and a
colored per-turn summary:
 
```
--- Zone map ---
 start                  type=normal     max=unlimited
 waypoint1              type=normal     max=1
 waypoint2              type=normal     max=1
 goal                   type=normal     max=unlimited
 
--- Simulation ---
D1-waypoint1
Turn   1 moved:   1 active:   2 delivered:   0 | D1-waypoint1
D1-waypoint2 D2-waypoint1
Turn   2 moved:   2 active:   2 delivered:   0 | D1-waypoint2 D2-waypoint1
...
```
 
Four turns. D2 cannot leave on turn 1 because the connection out of `start`
carries one drone per turn, so it follows one turn behind D1.
 
A drone flying toward a `restricted` zone is shown on its connection for the
first turn, then at its destination on the second:
 
```
D6-start-loop_a
D6-loop_a
```
 
Invalid input stops the program with a clear message. Syntax errors include the
line number and the cause, for example a hub declared with `[zone=flying]`:
 
```
Parse error: Line 3: invalid zone type 'flying'
```
 
A map where the end zone cannot be reached:
 
```
Simulation error: No path from 'start' to 'goal': the graph is disconnected or the way is blocked
```
 
## Algorithm and implementation strategy
 
### The problem
 
Finding a route for one drone is easy. The difficulty is that many drones share
a small number of zones and connections, each with its own capacity. A greedy
approach — give every drone the shortest route and resolve collisions as they
happen — sends the whole fleet down a single path and leaves alternative routes
empty.
 
### The approach: prioritized planning with a reservation table
 
Each drone plans its **entire route in time** before the simulation runs, and
books every zone and connection it will use. The next drone plans around those
bookings.
 
The reservation table (`reservation.py`) stores two counts:
 
- how many drones occupy a zone at the end of a given turn
- how many drones use a connection during a given turn
The pathfinder (`pathfinder.py`) runs **Dijkstra over `(zone, turn)` states**
rather than over zones alone, since being in a zone at turn 4 and at turn 5 are
different situations. From each state a drone can:
 
1. **wait** one turn, if its zone still has room at the next turn
2. **move** to a neighbor over a free connection, arriving one turn later
3. **fly to a restricted zone**, which books the connection for two turns and
   arrives on the second
The cost of a state is its turn number, so the first time the goal is popped
from the heap is the earliest possible arrival for that drone. Ties are broken
by a penalty that is lower for routes through `priority` zones, which
implements the "priority zones should be preferred" rule without a separate
pass. Any remaining tie is broken by zone name, so the result is deterministic:
when several routes are equally fast, every drone that has the choice takes the
same one.
 
### Why this satisfies the rules by construction
 
- **Occupancy is counted at the end of each turn.** A drone leaving a zone is
  not counted there, and a drone arriving is, so "drones moving out free up
  capacity for that same turn" comes out for free.
- **A restricted move is atomic.** The two-turn jump is only taken if the
  connection is free for both turns *and* the destination has room on the
  arrival turn. A drone therefore never starts a flight it cannot finish, which
  is exactly the rule that it may not wait on a connection.
- **No conflict resolution is needed at run time.** Because every plan is
  checked against the table before it is booked, the simulation is a replay of
  valid plans. There is no deadlock case to handle.
- **Distribution across paths emerges.** Nothing in the code is map-specific.
  When one branch is booked, the search finds that waiting costs more than
  taking a free alternative, and routes the drone there.
### Complexity and memory
 
For `D` drones, `Z` zones and a horizon of `T` turns, each drone's search
visits at most `Z × T` states, so planning is
**O(D × Z × T × log(Z × T))** overall. The reservation table holds one entry
per occupied zone-turn and link-turn, so memory is proportional to the total
number of drone moves rather than to the size of the state space.
 
**Paths are planned once, in `Simulation.setup()`, and never recalculated.**
Each drone stores its plan as a list of steps, and the simulation only reads
them back turn by turn.
 
### Known limitation
 
Drones are planned one at a time, in order. An early drone books a slot that a
later one might have used better, so the result is not provably optimal on
every possible map. On all ten provided maps the result matches the theoretical
lower bound.
 
### Interpretation of a rule
 
The subject states that a drone in a multi-turn movement "occupies the
connection during transit." This implementation therefore books the connection
for **both** turns of a flight toward a restricted zone. A looser reading —
freeing the connection as soon as the drone arrives — would lower the turn
count on maps built from chains of restricted zones. The stricter reading was
chosen because it cannot violate a capacity rule.
 
## Visual representation
 
### Colored terminal output
 
Before the simulation, the map is listed with each zone's type and capacity
(`unlimited` for the start and end zones). After each turn's movement line, a
summary line shows the turn number, how many drones moved, how many are still
active, how many have been delivered, and that turn's movements again in color.
 
Each zone name and each movement is colored with the `color` given in the map
file, using 256-color ANSI codes for names such as `gold`, `maroon` or
`violet`. A zone without a color, or with a name the terminal has no code for
(such as `rainbow`), falls back to a color for its type. Movements onto a
connection, toward a restricted zone, are shown in orange.
 
### Graphical interface
 
`make gui MAP=...` opens a tkinter window that replays the simulation:
 
- **Zones** are drawn at their map coordinates, filled with the color given in
  the map file, falling back to a color per zone type when the name is not a
  color the toolkit knows.
- **The number inside a zone** is how many drones are in it this turn.
- **A red ring** marks a zone that is at full capacity, which makes bottlenecks
  visible at a glance.
- **Orange dots on a connection** are drones in transit toward a restricted
  zone, labeled with their drone ID.
- **Thicker lines** mark connections with a higher capacity.
- **Dashed outlines** mark restricted zones; thicker outlines mark the start
  and end.
- **The header** shows the current turn, the delivered count and that turn's
  output line.
Controls: `Space` pauses and resumes, `Right` and `Left` step one turn at a
time, `R` restarts.
 
The interface turns the text output into something an observer can follow:
queues forming at gates, both branches of a fork filling up, and drones
suspended mid-connection on their way to a restricted zone.
 
## Performance
 
| Map | Drones | Result | Target |
| --- | --- | --- | --- |
| Linear path | 2 | 4 | ≤ 6 |
| Simple fork | 3 | 5 | ≤ 6 |
| Basic capacity | 4 | 6 | ≤ 8 |
| Dead end trap | 5 | 8 | ≤ 15 |
| Circular loop | 6 | 16 | ≤ 20 |
| Priority puzzle | 4 | 7 | ≤ 12 |
| Maze nightmare | 8 | 14 | ≤ 45 |
| Capacity hell | 12 | 18 | ≤ 60 |
| Ultimate challenge | 15 | 26 | ≤ 35 |
| **The Impossible Dream** | 25 | **43** | record: 45 |
 
Every result is at the theoretical minimum for the map: each one has a point
where only one drone can pass per turn, and the fleet is never idle at that
point.
 
Scaling: 500 drones on the challenger map plan in about 3 seconds and finish in
518 turns, again the minimum (19 turns for the first drone plus 499).
 
## Project structure
 
| File | Responsibility |
| --- | --- |
| `main.py` | Entry point, argument handling, error reporting |
| `parser.py` | Reads and validates map files |
| `graph.py` | `Zone`, `Connection`, `Graph`, reachability |
| `reservation.py` | `Step` and the `ReservationTable` |
| `pathfinder.py` | Dijkstra over `(zone, turn)` states |
| `drone.py` | A drone and its planned route |
| `simulation.py` | Plans all drones, then replays the plans |
| `visualizer.py` | Colored terminal output |
| `gui.py` | tkinter graphical interface |
 
## Resources
 
- Dijkstra's algorithm —
  <https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm>
- Cooperative and prioritized pathfinding, David Silver, "Cooperative
  Pathfinding" (AIIDE 2005) — the source of the reservation table idea used
  here
- Multi-Agent Path Finding overview —
  <https://en.wikipedia.org/wiki/Multi-agent_pathfinding>
- `heapq` documentation — <https://docs.python.org/3/library/heapq.html>
- `tkinter` Canvas documentation —
  <https://docs.python.org/3/library/tkinter.html>
- PEP 484 (type hints) and PEP 257 (docstrings)
### Use of AI
 
AI was used on the following parts:
 
- **Algorithm design.** Discussing why Dijkstra fits this problem while
  minimum-spanning-tree algorithms do not, and why a per-turn conflict resolver
  sends every drone down one path. This led to the reservation table design.
- **Debugging.** Tracing a zone-capacity violation caused by counting a drone
  in transit as leaving its zone, and narrowing down a search that never left
  the start zone.
- **Tooling.** Setting up the virtual environment in the Makefile and handling
  a missing tkinter or display without crashing.
- **Review.** Checking edge cases (self-loops, disconnected graphs, blocked
  routes, zero capacities), and reviewing the code against `flake8` and
  `mypy --strict`.
Every algorithmic decision, the rule interpretation documented above and the
final code were reviewed, tested and are fully understood by the author.
 
 