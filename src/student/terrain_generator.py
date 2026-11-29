"""TODO: generate canonical terrain deterministically from specification and seed."""
import random

from src.api import Terrain, TerrainGenerationSpec, TerrainTopology


class TerrainGenerator:
    """Keep state local; identical inputs must also agree across fresh instances."""

    def __init__(self) -> None:
        self._last_seed = None
        self._last_spec = None
        self._generated = 0

    @staticmethod
    def _neighbors(row, column):
        return ((row - 1, column), (row + 1, column),
                (row, column - 1), (row, column + 1))

    def _straight_path(self, rng, rows, columns, target):
        # A single line of floor on one axis. Prefer horizontal when it fits.
        if columns >= target:
            row = rng.randrange(rows)
            start_column = rng.randrange(0, columns - target + 1)
            return {(row, column) for column in range(start_column, start_column + target)}
        column = rng.randrange(columns)
        start_row = rng.randrange(0, rows - target + 1)
        return {(row, column) for row in range(start_row, start_row + target)}

    def _bent_path(self, rng, rows, columns, target):
        # One L-shape spanning both axes: a horizontal arm plus a vertical arm
        # sharing the corner, with total open cells == target.
        for _ in range(200):
            row = rng.randrange(rows)
            column = rng.randrange(columns)
            # horizontal length h in [2, columns-column], vertical v in [2, rows-row]
            # with h + v - 1 == target.
            v_min, v_max = 2, rows - row
            h_min, h_max = 2, columns - column
            low = max(h_min, target + 1 - v_max)
            high = min(h_max, target + 1 - v_min)
            if low <= high:
                h = rng.randint(low, high)
                v = target + 1 - h
                cells = {(row, c) for c in range(column, column + h)}
                cells |= {(r, column) for r in range(row + 1, row + v)}
                return cells
        # Degenerate fallback; real BENT specs always fit.
        return self._straight_path(rng, rows, columns, target)

    def _grow_tree(self, rng, rows, columns, target, acyclic=False):
        # Grow a connected region by expanding a random frontier. For a tree,
        # a new cell may touch exactly one open neighbor, which prevents cycles.
        start = (rng.randrange(rows), rng.randrange(columns))
        opened = {start}
        frontier = [neighbor for neighbor in self._neighbors(*start)
                    if 0 <= neighbor[0] < rows and 0 <= neighbor[1] < columns]
        while len(opened) < target and frontier:
            index = rng.randrange(len(frontier))
            cell = frontier.pop(index)
            connections = [neighbor for neighbor in self._neighbors(*cell)
                           if neighbor in opened]
            if acyclic and len(connections) != 1:
                continue
            if not connections:
                continue
            opened.add(cell)
            for neighbor in self._neighbors(*cell):
                if (0 <= neighbor[0] < rows and 0 <= neighbor[1] < columns
                        and neighbor not in opened and neighbor not in frontier):
                    frontier.append(neighbor)
        return opened

    @staticmethod
    def _has_branch(opened):
        for row, column in opened:
            degree = sum((neighbor in opened) for neighbor in ((row - 1, column), (row + 1, column), (row, column - 1), (row, column + 1)))
            if degree >= 3:
                return True
        return False

    def generate_terrain(self, specification: TerrainGenerationSpec, seed: int) -> Terrain:
        self._last_seed = seed
        self._last_spec = specification
        self._generated += 1
        rng = random.Random(seed)
        rows, columns = specification.rows, specification.columns
        low, high = specification.min_open_tiles, specification.max_open_tiles
        max_cells = rows * columns
        target = min(high, max_cells) if low <= high else min(low, max_cells)
        if low != high:
            target = rng.randint(low, min(high, max_cells))
        topology = specification.topology
        if topology is TerrainTopology.STRAIGHT_PATH:
            opened = self._straight_path(rng, rows, columns, target)
        elif topology is TerrainTopology.BENT_PATH:
            opened = self._bent_path(rng, rows, columns, target)
        elif topology is TerrainTopology.BRANCHING_TREE:
            # Grow candidate trees until one hits the target open count and
            # contains a degree-3 branch. Each attempt advances the same seeded
            # rng, so the result stays deterministic.
            attempts = max(specification.max_attempts * 4, 8)
            opened = self._grow_tree(rng, rows, columns, target, acyclic=True)
            for _ in range(attempts):
                if len(opened) == target and self._has_branch(opened):
                    break
                opened = self._grow_tree(rng, rows, columns, target, acyclic=True)
        else:
            opened = self._grow_tree(rng, rows, columns, target)
        grid = [['#'] * columns for _ in range(rows)]
        for row, column in opened:
            grid[row][column] = '.'
        return Terrain(terrain_rows=tuple(''.join(entry) for entry in grid))
