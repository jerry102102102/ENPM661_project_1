# ENPM661 Project 1 - 8 Puzzle BFS

## Setup (uv, Python 3.11)

```bash
uv venv --python 3.11
uv sync
```

Note: `pyproject.toml` is configured with `tool.uv.package = false`, so this repo is treated as a script project (dependency-managed by `uv`, but not installed as an editable package).

## Run (random demo)

```bash
uv run python run_random_demo.py --scramble 30 --seed 0 --out outputs
```

## Run with visualization

```bash
uv run python run_random_demo.py --scramble 20 --seed 1 --viz
```

## Batch test (5 random states, seeds 0~4)

```bash
uv run python run_random_demo.py --test5 --scramble 30 --out outputs
```

## Custom initial state

```bash
uv run python proj1_firstname_lastname.py --initial "1 2 3 4 5 6 0 7 8" --out outputs
```

## Outputs

The program writes:

- `Nodes.txt`
- `NodesInfo.txt`
- `nodePath.txt`

For batch mode, each case is written under `outputs/case_i/`.

## Implementation Overview

This project implements the 8-puzzle solver with a clear separation between environment logic and search logic:

- `EightPuzzleEnv`
  - Defines the state format as a row-major `tuple[int, ...]` of length 9.
  - Provides `goal_state()`, `find_blank()`, `actions()`, `step()`, and `neighbors()`.
  - Generates random solvable initial states by scrambling from the goal state (`random_state()`), which avoids unsolvable parity cases.

- `BFSSolver`
  - Uses Breadth-First Search (BFS) to guarantee the shortest solution path (in number of moves).
  - Stores nodes as `NodeInfo(index, parent, state)` and uses a queue of node indices.
  - Uses a `visited` set of hashable tuple states, and marks states as visited at enqueue time to avoid duplicates in the queue.
  - Stops immediately when the goal state is popped from the queue.
  - Reconstructs the solution path using parent pointers (`reconstruct_path()`).

## BFS Flow (High Level)

1. Create root node with `index = 0` and `parent = -1`.
2. Push root index into the queue and add root state to `visited`.
3. Repeatedly pop a node index from the queue (this node is considered explored).
4. If it is the goal, backtrack through parent indices to build the path.
5. Otherwise, expand neighbors in a fixed action order (`UP`, `DOWN`, `LEFT`, `RIGHT`), enqueue unseen states, and record parent-child relationships.

## Output File Generation

The solver writes the three required text files:

- `Nodes.txt`
  - Contains explored states (one state per line, row-major order).

- `NodesInfo.txt`
  - Contains all generated tree nodes in the format:
    `NodeIndex ParentNodeIndex s0 s1 s2 s3 s4 s5 s6 s7 s8`

- `nodePath.txt`
  - Contains the solution path from start to goal.
  - Each line is written in **column-major order** (teacher requirement).
  - A helper converts row-major `(a,b,c,d,e,f,g,h,i)` into `a d g b e h c f i`.

An internal assertion is included to validate the expected column-major conversion for the goal state example.

## Visualization (Matplotlib)

The optional visualization (`--viz`) displays the solution path step-by-step:

- Draws a 3x3 grid using matplotlib.
- Displays tiles `1-8`; `0` is treated as the blank tile and not shown.
- Updates one board per step with `plt.pause(interval)` (default 1 second).
- Uses interactive mode (`plt.ion()`) to avoid the window freezing during updates.

## Batch Test Mode

The project includes a batch mode for the required multi-case testing:

- `--test5` runs 5 reproducible random cases (seeds `0..4`).
- Each case writes to a separate output directory (e.g., `outputs/case_1/`).
- Prints a summary for each case:
  - initial state
  - solved steps
  - explored nodes count
  - elapsed time
  - success/fail
