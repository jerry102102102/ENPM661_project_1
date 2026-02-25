from __future__ import annotations

import argparse
import random
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

State = tuple[int, ...]


@dataclass(frozen=True)
class NodeInfo:
    index: int
    parent: int
    state: State


@dataclass
class SolveResult:
    success: bool
    goal_index: int
    nodes: list[NodeInfo]
    explored_states: list[State]
    path_states: list[State]
    elapsed_sec: float
    message: str = ""


class EightPuzzleEnv:
    ACTIONS_ORDER = ("UP", "DOWN", "LEFT", "RIGHT")

    def __init__(self, goal: State = (1, 2, 3, 4, 5, 6, 7, 8, 0)) -> None:
        self._goal = goal
        self._validate_state(goal)

    @staticmethod
    def _validate_state(state: State) -> None:
        if len(state) != 9:
            raise ValueError("State must have 9 elements.")
        if set(state) != set(range(9)):
            raise ValueError("State must contain digits 0-8 exactly once.")

    def goal_state(self) -> State:
        return self._goal

    def find_blank(self, state: State) -> int:
        return state.index(0)

    def actions(self, state: State) -> list[str]:
        blank = self.find_blank(state)
        row, col = divmod(blank, 3)
        actions: list[str] = []
        for action in self.ACTIONS_ORDER:
            if action == "UP" and row > 0:
                actions.append(action)
            elif action == "DOWN" and row < 2:
                actions.append(action)
            elif action == "LEFT" and col > 0:
                actions.append(action)
            elif action == "RIGHT" and col < 2:
                actions.append(action)
        return actions

    def step(self, state: State, action: str) -> Optional[State]:
        blank = self.find_blank(state)
        row, col = divmod(blank, 3)
        target: Optional[int] = None

        if action == "UP" and row > 0:
            target = blank - 3
        elif action == "DOWN" and row < 2:
            target = blank + 3
        elif action == "LEFT" and col > 0:
            target = blank - 1
        elif action == "RIGHT" and col < 2:
            target = blank + 1
        else:
            return None

        s = list(state)
        s[blank], s[target] = s[target], s[blank]
        return tuple(s)

    def neighbors(self, state: State) -> list[State]:
        result: list[State] = []
        for action in self.actions(state):
            nxt = self.step(state, action)
            if nxt is not None:
                result.append(nxt)
        return result

    def random_state(self, scramble_moves: int = 30, seed: Optional[int] = None) -> State:
        rng = random.Random(seed)
        current = self.goal_state()
        prev: Optional[State] = None

        for _ in range(scramble_moves):
            candidates = self.neighbors(current)
            if prev is not None:
                filtered = [s for s in candidates if s != prev]
                if filtered:
                    candidates = filtered
            nxt = rng.choice(candidates)
            prev, current = current, nxt
        return current


class BFSSolver:
    def __init__(self, env: EightPuzzleEnv) -> None:
        self.env = env

    def solve(
        self,
        initial_state: State,
        goal_state: Optional[State] = None,
        time_limit_sec: float = 600,
    ) -> SolveResult:
        self.env._validate_state(initial_state)
        goal = goal_state if goal_state is not None else self.env.goal_state()
        self.env._validate_state(goal)

        start_time = time.perf_counter()
        nodes: list[NodeInfo] = [NodeInfo(index=0, parent=-1, state=initial_state)]
        explored_states: list[State] = []
        visited: set[State] = {initial_state}  # Mark visited on enqueue.
        queue: deque[int] = deque([0])  # Queue stores node indices only.

        while queue:
            if time.perf_counter() - start_time > time_limit_sec:
                elapsed = time.perf_counter() - start_time
                return SolveResult(
                    success=False,
                    goal_index=-1,
                    nodes=nodes,
                    explored_states=explored_states,
                    path_states=[],
                    elapsed_sec=elapsed,
                    message=f"Time limit exceeded ({time_limit_sec}s).",
                )

            current_idx = queue.popleft()
            current_node = nodes[current_idx]
            explored_states.append(current_node.state)

            if current_node.state == goal:
                path = self.reconstruct_path(nodes, current_idx)
                elapsed = time.perf_counter() - start_time
                return SolveResult(
                    success=True,
                    goal_index=current_idx,
                    nodes=nodes,
                    explored_states=explored_states,
                    path_states=path,
                    elapsed_sec=elapsed,
                    message="Solved.",
                )

            for child_state in self.env.neighbors(current_node.state):
                if child_state in visited:
                    continue
                visited.add(child_state)
                child_idx = len(nodes)
                nodes.append(NodeInfo(index=child_idx, parent=current_idx, state=child_state))
                queue.append(child_idx)

        elapsed = time.perf_counter() - start_time
        return SolveResult(
            success=False,
            goal_index=-1,
            nodes=nodes,
            explored_states=explored_states,
            path_states=[],
            elapsed_sec=elapsed,
            message="No solution found.",
        )

    @staticmethod
    def reconstruct_path(nodes: list[NodeInfo], goal_index: int) -> list[State]:
        if goal_index < 0:
            return []

        path: list[State] = []
        idx = goal_index
        while idx != -1:
            node = nodes[idx]
            path.append(node.state)
            idx = node.parent
        path.reverse()
        return path

    @staticmethod
    def to_column_major(state: State) -> list[int]:
        return [state[r * 3 + c] for c in range(3) for r in range(3)]

    @classmethod
    def to_column_major_line(cls, state: State) -> str:
        return " ".join(str(v) for v in cls.to_column_major(state))

    @staticmethod
    def _state_line(state: State) -> str:
        return " ".join(str(v) for v in state)

    def write_outputs(
        self,
        nodes: list[NodeInfo],
        explored_states: list[State],
        path_states: list[State],
        out_dir: str | Path,
    ) -> None:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        nodes_txt = out_path / "Nodes.txt"
        nodesinfo_txt = out_path / "NodesInfo.txt"
        nodepath_txt = out_path / "nodePath.txt"

        with nodes_txt.open("w", encoding="utf-8") as f:
            for state in explored_states:
                f.write(self._state_line(state) + "\n")

        with nodesinfo_txt.open("w", encoding="utf-8") as f:
            for node in nodes:
                f.write(f"{node.index} {node.parent} {self._state_line(node.state)}\n")

        with nodepath_txt.open("w", encoding="utf-8") as f:
            for state in path_states:
                f.write(self.to_column_major_line(state) + "\n")


def visualize_path(path_states: list[State], interval_sec: float = 1.0) -> None:
    if not path_states:
        return
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("matplotlib is required for --viz.") from exc

    plt.ion()
    fig, ax = plt.subplots(figsize=(4, 4))
    for step_idx, state in enumerate(path_states):
        ax.clear()
        ax.set_xlim(0, 3)
        ax.set_ylim(0, 3)
        ax.set_aspect("equal")
        ax.invert_yaxis()
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"Step {step_idx}/{len(path_states) - 1}")

        for i in range(4):
            ax.plot([0, 3], [i, i], color="black", linewidth=1.5)
            ax.plot([i, i], [0, 3], color="black", linewidth=1.5)

        for idx, val in enumerate(state):
            if val == 0:
                continue
            row, col = divmod(idx, 3)
            ax.text(col + 0.5, row + 0.5, str(val), ha="center", va="center", fontsize=22)

        fig.canvas.draw()
        fig.canvas.flush_events()
        plt.pause(interval_sec)

    plt.ioff()
    plt.show()


def parse_state(text: str) -> State:
    normalized = text.replace(",", " ").strip()
    parts = [p for p in normalized.split() if p]
    if len(parts) != 9:
        raise ValueError("--initial must contain exactly 9 integers.")
    values = tuple(int(x) for x in parts)
    EightPuzzleEnv._validate_state(values)
    return values


def _validate_column_major_assert() -> None:
    goal = (1, 2, 3, 4, 5, 6, 7, 8, 0)
    line = BFSSolver.to_column_major_line(goal)
    assert line == "1 4 7 2 5 8 3 6 0", f"Unexpected column-major line: {line}"


def _run_case(
    env: EightPuzzleEnv,
    solver: BFSSolver,
    initial_state: State,
    out_dir: Path,
    time_limit_sec: float,
    visualize: bool,
    interval_sec: float,
) -> SolveResult:
    goal = env.goal_state()
    result = solver.solve(initial_state, goal_state=goal, time_limit_sec=time_limit_sec)
    solver.write_outputs(result.nodes, result.explored_states, result.path_states, out_dir)
    if visualize and result.success:
        visualize_path(result.path_states, interval_sec=interval_sec)
    return result


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ENPM661 Project 1: 8-puzzle BFS solver")
    parser.add_argument("--scramble", type=int, default=30, help="Random scramble steps (default: 30)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for a single run")
    parser.add_argument("--out", type=str, default="outputs", help="Output directory (default: outputs)")
    parser.add_argument("--time_limit", type=float, default=600, help="Time limit per case in seconds")
    parser.add_argument("--viz", action="store_true", help="Visualize solution path with matplotlib")
    parser.add_argument("--interval", type=float, default=1.0, help="Visualization interval in seconds")
    parser.add_argument("--batch", type=int, default=1, help="Run N random cases (seeds 0..N-1)")
    parser.add_argument("--test5", action="store_true", help="Shortcut for batch test with 5 cases (seeds 0..4)")
    parser.add_argument(
        "--initial",
        type=str,
        default=None,
        help='Custom initial state, e.g. "1 2 3 4 5 6 0 7 8" or "1,2,3,4,5,6,0,7,8"',
    )
    return parser


def main() -> None:
    _validate_column_major_assert()
    args = build_arg_parser().parse_args()

    env = EightPuzzleEnv()
    solver = BFSSolver(env)
    base_out = Path(args.out)

    if args.test5:
        args.batch = 5

    if args.initial is not None:
        initial = parse_state(args.initial)
        result = _run_case(
            env=env,
            solver=solver,
            initial_state=initial,
            out_dir=base_out,
            time_limit_sec=args.time_limit,
            visualize=args.viz,
            interval_sec=args.interval,
        )
        print(f"initial state: {' '.join(map(str, initial))}")
        print(f"success: {result.success}")
        print(f"solved steps: {max(len(result.path_states) - 1, -1)}")
        print(f"explored nodes count: {len(result.explored_states)}")
        print(f"tree nodes count: {len(result.nodes)}")
        print(f"elapsed time: {result.elapsed_sec:.6f} s")
        if not result.success:
            print(f"message: {result.message}")
        return

    batch_n = max(1, args.batch)
    if batch_n == 1:
        initial = env.random_state(scramble_moves=args.scramble, seed=args.seed)
        result = _run_case(
            env=env,
            solver=solver,
            initial_state=initial,
            out_dir=base_out,
            time_limit_sec=args.time_limit,
            visualize=args.viz,
            interval_sec=args.interval,
        )
        print(f"initial state: {' '.join(map(str, initial))}")
        print(f"success: {result.success}")
        print(f"solved steps: {max(len(result.path_states) - 1, -1)}")
        print(f"explored nodes count: {len(result.explored_states)}")
        print(f"tree nodes count: {len(result.nodes)}")
        print(f"elapsed time: {result.elapsed_sec:.6f} s")
        if not result.success:
            print(f"message: {result.message}")
        return

    for i in range(batch_n):
        case_seed = i
        case_out = base_out / f"case_{i + 1}"
        initial = env.random_state(scramble_moves=args.scramble, seed=case_seed)
        result = _run_case(
            env=env,
            solver=solver,
            initial_state=initial,
            out_dir=case_out,
            time_limit_sec=args.time_limit,
            visualize=args.viz,
            interval_sec=args.interval,
        )
        print(f"[case_{i + 1}]")
        print(f"initial state: {' '.join(map(str, initial))}")
        print(f"success: {result.success}")
        print(f"solved steps: {max(len(result.path_states) - 1, -1)}")
        print(f"explored nodes count: {len(result.explored_states)}")
        print(f"tree nodes count: {len(result.nodes)}")
        print(f"elapsed time: {result.elapsed_sec:.6f} s")
        if not result.success:
            print(f"message: {result.message}")
        print()


if __name__ == "__main__":
    main()

