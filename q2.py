"""
Sokoban Solver using SAT (Boilerplate)
--------------------------------------
Instructions:
- Implement encoding of Sokoban into CNF.
- Use PySAT to solve the CNF and extract moves.
- Ensure constraints for player movement, box pushes, and goal conditions.

Grid Encoding:
- 'P' = Player
- 'B' = Box
- 'G' = Goal
- '#' = Wall
- '.' = Empty space
"""

from pysat.formula import CNF
from pysat.solvers import Solver

DIRS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}


class SokobanEncoder:
    def __init__(self, grid, T):
        """
        Initialize encoder with grid and time limit.

        Args:
            grid (list[list[str]]): Sokoban grid.
            T (int): Max number of steps allowed.
        """
        self.grid, self.T = grid, T
        self.N = len(grid)
        if self.N == 0:
            raise ValueError("Grid must be non-empty")
        self.M = len(grid[0])
        if self.M == 0:
            raise ValueError("Grid must be non-empty")

        self.goals, self.boxes, self.player_start = [], [], None
        self._parse_grid()

        self.num_boxes = len(self.boxes)
        self.cnf = CNF()
        self.player_var_offset = (self.T + 1) * self.N * self.M
        self.box_var_offset = (self.T + 1) * self.num_boxes * self.N * self.M
        self.move_ops, self.push_ops = [], []
        self.deadlock_cells = set()
        self.debug = False

        self._build_actions()
        self.n_move_ops = len(self.move_ops)
        self.n_push_ops = len(self.push_ops)
        self.n_wait_ops = 1
        self.ops_per_t = (self.n_move_ops + self.n_push_ops + self.n_wait_ops)
        self.cells = [
            (i, j)
            for i in range(self.N)
            for j in range(self.M)
            if self.grid[i][j] != '#'
        ]

    def emit(self, clause):
        self.cnf.append(clause); return clause

    def _parse_grid(self):
        for row in range(self.N):
            for col in range(self.M):
                cell_content = self.grid[row][col]
                if cell_content == 'P':
                    self.player_start = (row, col)
                elif cell_content == 'B':
                    self.boxes.append((row, col))
                elif cell_content == 'G':
                    self.goals.append((row, col))

    def _is_wall(self, row, col):
        return not (0 <= row < self.N and 0 <= col < self.M) or self.grid[row][col] == '#'

    def is_open(self, row, col):
        return 0 <= row < self.N and 0 <= col < self.M and self.grid[row][col] != '#'

    def is_corner_deadlock(self, row, col):
        up = self._is_wall(row-1, col)
        down = self._is_wall(row+1, col)
        left = self._is_wall(row, col-1)
        right = self._is_wall(row, col+1)
        return (up and left) or (up and right) or (down and left) or (down and right)

    def _detect_deadlocks(self):
        goal_positions = set(self.goals)
        for row in range(self.N):
            for col in range(self.M):
                if self.grid[row][col] == '#' or (row, col) in goal_positions:
                    continue
                adjacent_walls = [self._is_wall(row+delta_row, col+delta_col) for delta_row, delta_col in [(-1,0), (1,0), (0,-1), (0,1)]]
                if self.is_corner_deadlock(row, col) or sum(adjacent_walls) >= 3:
                    self.deadlock_cells.add((row, col))
        from collections import deque
        reachable_cells = set(self.goals)
        queue = deque(goal_pos for goal_pos in self.goals if self.grid[goal_pos[0]][goal_pos[1]] != '#')
        while queue:
            current_row, current_col = queue.popleft()
            for delta_x, delta_y in DIRS.values():
                box_row, box_col = current_row - delta_x, current_col - delta_y
                player_row, player_col = current_row - 2*delta_x, current_col - 2*delta_y
                if (0 <= box_row < self.N and 0 <= box_col < self.M and 0 <= player_row < self.N and 0 <= player_col < self.M
                    and self.grid[box_row][box_col] != '#' and self.grid[player_row][player_col] != '#' and (box_row, box_col) not in reachable_cells):
                    reachable_cells.add((box_row, box_col)); queue.append((box_row, box_col))
        for row in range(self.N):
            for col in range(self.M):
                if self.grid[row][col] != '#' and (row, col) not in goal_positions and (row, col) not in reachable_cells:
                    self.deadlock_cells.add((row, col))

    def _build_actions(self):
        for row in range(self.N):
            for col in range(self.M):
                if self.grid[row][col] == '#':
                    continue
                for direction, (delta_row, delta_col) in DIRS.items():
                    next_row, next_col = row + delta_row, col + delta_col
                    if 0 <= next_row < self.N and 0 <= next_col < self.M and self.grid[next_row][next_col] != '#':
                        self.move_ops.append((row, col, direction))
                        push_target_row, push_target_col = next_row + delta_row, next_col + delta_col
                        if 0 <= push_target_row < self.N and 0 <= push_target_col < self.M and self.grid[push_target_row][push_target_col] != '#':
                            self.push_ops.append((row, col, direction))

    def var_player(self, row, col, timestep):
        return 1 + timestep * (self.N * self.M) + row * self.M + col

    def var_box(self, box_index, row, col, timestep):
        return 1 + self.player_var_offset + timestep * (self.num_boxes * self.N * self.M) + box_index * (self.N * self.M) + row * self.M + col

    def Vp(self, r, c, t):
        return self.var_player(r, c, t)

    def Vb(self, b, r, c, t):
        return self.var_box(b, r, c, t)

    def _action_base(self):
        return 1 + self.player_var_offset + self.box_var_offset

    def var_action_move_idx(self, action_index, timestep):
        return self._action_base() + timestep * self.ops_per_t + action_index

    def var_action_push_idx(self, action_index, timestep):
        return self._action_base() + timestep * self.ops_per_t + self.n_move_ops + action_index

    def var_action_wait_idx(self, timestep):
        return self._action_base() + timestep * self.ops_per_t + self.n_move_ops + self.n_push_ops

    def _at_most_one(self, variable_list):
        add_clause = self.cnf.append
        for first_index in range(len(variable_list)):
            for second_index in range(first_index + 1, len(variable_list)):
                add_clause([-variable_list[first_index], -variable_list[second_index]])

    def _exactly_one(self, variable_list):
        if not variable_list:
            return
        self.cnf.append(variable_list)
        self._at_most_one(variable_list)

    def _preserve_all_boxes(self, action_variable, timestep, exclude=None):
        add_clause = self.cnf.append
        for box_index in range(self.num_boxes):
            for (row, col) in self.cells:
                if exclude is not None and (row, col) == exclude:
                    continue
                add_clause([-action_variable, -self.var_box(box_index, row, col, timestep), self.var_box(box_index, row, col, timestep + 1)])

    def _forbid_walls(self):
        add_clause = self.cnf.append
        for timestep in range(self.T + 1):
            for row in range(self.N):
                for col in range(self.M):
                    if self.grid[row][col] == '#':
                        add_clause([-self.var_player(row, col, timestep)])
                        for box_index in range(self.num_boxes):
                            add_clause([-self.var_box(box_index, row, col, timestep)])

    def _unique_positions_per_tick(self):
        for timestep in range(self.T + 1):
            self._exactly_one([self.var_player(row, col, timestep) for (row, col) in self.cells])
            for box_index in range(self.num_boxes):
                self._exactly_one([self.var_box(box_index, row, col, timestep) for (row, col) in self.cells])
            for (row, col) in self.cells:
                self._at_most_one([self.var_box(box_index, row, col, timestep) for box_index in range(self.num_boxes)])

    def _set_initial_state(self):
        add_clause = self.cnf.append
        if not self.player_start:
            add_clause([])
            return False
        row, col = self.player_start
        add_clause([self.var_player(row, col, 0)])
        for box_index, (br, bc) in enumerate(self.boxes):
            add_clause([self.var_box(box_index, br, bc, 0)])
        return True

    def _one_action_per_tick(self):
        for timestep in range(self.T):
            mv = [self.var_action_move_idx(i, timestep) for i in range(self.n_move_ops)]
            pv = [self.var_action_push_idx(i, timestep) for i in range(self.n_push_ops)]
            wv = [self.var_action_wait_idx(timestep)]
            self._exactly_one(mv + pv + wv)

    def _wire_action_effects(self):
        add_clause = self.cnf.append
        for timestep in range(self.T):
            wait_var = self.var_action_wait_idx(timestep)
            for (row, col) in self.cells:
                add_clause([-wait_var, -self.var_player(row, col, timestep), self.var_player(row, col, timestep + 1)])
                for box_index in range(self.num_boxes):
                    add_clause([-wait_var, -self.var_box(box_index, row, col, timestep), self.var_box(box_index, row, col, timestep + 1)])

            for mi, (sr, sc, direction) in enumerate(self.move_ops):
                dr, dc = DIRS[direction]
                tr, tc = sr + dr, sc + dc
                act = self.var_action_move_idx(mi, timestep)
                add_clause([-act, self.var_player(sr, sc, timestep)])
                for b in range(self.num_boxes):
                    add_clause([-act, -self.var_box(b, tr, tc, timestep)])
                add_clause([-act, self.var_player(tr, tc, timestep + 1)])
                self._preserve_all_boxes(act, timestep)

            for pi, (sr, sc, direction) in enumerate(self.push_ops):
                dr, dc = DIRS[direction]
                br, bc = sr + dr, sc + dc
                tr, tc = br + dr, bc + dc
                act = self.var_action_push_idx(pi, timestep)
                add_clause([-act, self.var_player(sr, sc, timestep)])
                add_clause([-act] + [self.var_box(b, br, bc, timestep) for b in range(self.num_boxes)])
                for b in range(self.num_boxes):
                    add_clause([-act, -self.var_box(b, tr, tc, timestep)])
                add_clause([-act, self.var_player(br, bc, timestep + 1)])
                for b in range(self.num_boxes):
                    add_clause([-act, -self.var_box(b, br, bc, timestep), self.var_box(b, tr, tc, timestep + 1)])
                self._preserve_all_boxes(act, timestep, exclude=(br, bc))

    def _index_actions(self):
        by_player_move_target = {}
        by_player_push_target = {}
        by_box_target = {}
        for mi, (sr, sc, direction) in enumerate(self.move_ops):
            dr, dc = DIRS[direction]
            tr, tc = sr + dr, sc + dc
            if self.grid[tr][tc] != '#':
                by_player_move_target.setdefault((tr, tc), []).append(mi)
        for pi, (sr, sc, direction) in enumerate(self.push_ops):
            dr, dc = DIRS[direction]
            pr, pc = sr + dr, sc + dc
            tr, tc = pr + dr, pc + dc
            if self.grid[pr][pc] != '#' and self.grid[tr][tc] != '#':
                by_player_push_target.setdefault((pr, pc), []).append(pi)
                by_box_target.setdefault((tr, tc), []).append(pi)
        return by_player_move_target, by_player_push_target, by_box_target

    def _justify_next_state_from_actions(self, p_moves, p_pushes, b_pushes):
        add_clause = self.cnf.append
        for timestep in range(self.T):
            wait_var = self.var_action_wait_idx(timestep)
            for (row, col) in self.cells:
                clause = [-self.var_player(row, col, timestep + 1), wait_var]
                for idx in p_moves.get((row, col), []):
                    clause.append(self.var_action_move_idx(idx, timestep))
                for idx in p_pushes.get((row, col), []):
                    clause.append(self.var_action_push_idx(idx, timestep))
                add_clause(clause)

            for b in range(self.num_boxes):
                for (row, col) in self.cells:
                    clause = [-self.var_box(b, row, col, timestep + 1), self.var_box(b, row, col, timestep)]
                    for idx in b_pushes.get((row, col), []):
                        clause.append(self.var_action_push_idx(idx, timestep))
                    add_clause(clause)

    def _forbid_player_box_overlap(self):
        add_clause = self.cnf.append
        for timestep in range(self.T + 1):
            for (row, col) in self.cells:
                p = self.var_player(row, col, timestep)
                for b in range(self.num_boxes):
                    add_clause([-p, -self.var_box(b, row, col, timestep)])

    def _goals_mandatory_at_T(self):
        for (gr, gc) in self.goals:
            self._exactly_one([self.var_box(b, gr, gc, self.T) for b in range(self.num_boxes)])

    def encode(self):
        cnf, add_clause = self.cnf, self.cnf.append
        if len(self.boxes) != len(self.goals):
            add_clause([])
            return cnf
        self._forbid_walls()
        self._unique_positions_per_tick()
        if not self._set_initial_state():
            return cnf
        self._one_action_per_tick()
        self._wire_action_effects()
        p_moves, p_pushes, b_pushes = self._index_actions()
        self._justify_next_state_from_actions(p_moves, p_pushes, b_pushes)
        self._forbid_player_box_overlap()
        self._goals_mandatory_at_T()
        return cnf


def decode(model, encoder):
    max_timesteps = encoder.T
    if not model:
        return []
    model_variables = set(model)
    move_sequence, has_any_action = [], False
    for timestep in range(max_timesteps):
        if encoder.var_action_wait_idx(timestep) in model_variables:
            has_any_action = True
            continue
        selected_direction = None
        for push_idx, (_, _, direction) in enumerate(encoder.push_ops):
            if encoder.var_action_push_idx(push_idx, timestep) in model_variables:
                selected_direction = direction
                break
        if selected_direction is None:
            for move_idx, (_, _, direction) in enumerate(encoder.move_ops):
                if encoder.var_action_move_idx(move_idx, timestep) in model_variables:
                    selected_direction = direction
                    break
        if selected_direction is None:
            continue
        has_any_action = True
        move_sequence.append(selected_direction)
    return move_sequence if has_any_action else []


def solve_sokoban(grid, T):
    """
    DO NOT MODIFY THIS FUNCTION.

    Solve Sokoban using SAT encoding.

    Args:
        grid (list[list[str]]): Sokoban grid.
        T (int): Max number of steps allowed.

    Returns:
        list[str] or "unsat": Move sequence or unsatisfiable.
    """
    encoder = SokobanEncoder(grid, T)
    cnf = encoder.encode()

    with Solver(name='g3') as solver:
        solver.append_formula(cnf)
        if not solver.solve():
            return -1

        model = solver.get_model()
        if not model:
            return -1

        return decode(model, encoder)


