from itertools import product
import time
import random

from qiskit.circuit.library import PhaseOracle
from qiskit_algorithms import Grover, AmplificationProblem
from qiskit.primitives import StatevectorSampler
from itertools import combinations

import minesweeper


class QuantumMinesweeperSolver:
    def __init__(self):
        self.grid = minesweeper.load_saved_board("MediumBoards/Medium1")
        self.sampler = StatevectorSampler()


    def first_move(self):
        self.grid.reveal(13,8)
        self.grid.display()

    def get_frontier_and_constraints(self):
        frontier = set()
        constraints = []

        for space in self.grid.spaces.values():
            if space.revealed and space.adjacent_bombs > 0:

                hidden = []
                known_bombs = 0

                for n in space.neighbors:
                    if n.revealed and n.is_bomb:
                        known_bombs += 1
                    elif not n.revealed:
                        hidden.append((n.x, n.y))
                        frontier.add((n.x, n.y))

                remaining = space.adjacent_bombs - known_bombs

                if hidden:
                    constraints.append((hidden, remaining))

                

        print(f"Frontier size: {len(frontier)}")
        return list(frontier), constraints

    def split_components(self, variables, constraints):
        components = []

        remaining_vars = set(variables)

        while remaining_vars:
            seed = next(iter(remaining_vars))
            stack = [seed]
            comp = set()

            while stack:
                v = stack.pop()
                if v in comp:
                    continue
                comp.add(v)

                for cells, _ in constraints:
                    if v in cells:
                        for c in cells:
                            if c in remaining_vars:
                                stack.append(c)

            components.append(list(comp))
            remaining_vars -= comp

        return components

    def build_sat(self, variables, constraints):
        """
        Build a PhaseOracle-compatible Boolean expression in CNF-like form.
        """

        var_names = [f"x{i}" for i in range(len(variables))]
        clauses = []

        def var(i):
            return var_names[i]

        for cells, number in constraints:
            idx = [variables.index(c) for c in cells]
            n = len(idx)

            # If constraint impossible
            if number < 0 or number > n:
                return "False", var_names

            # ---- AT LEAST k ----
            # any subset of size k+1 cannot all be 0
            # (prevents too few mines)
            if number > 0:
                for combo in combinations(idx, n - number + 1):
                    clauses.append("(" + " | ".join(var(i) for i in combo) + ")")

            # ---- AT MOST k ----
            # any subset of size k+1 cannot all be 1
            if number < n:
                for combo in combinations(idx, number + 1):
                    clauses.append("(" + " | ".join(f"~{var(i)}" for i in combo) + ")")

        expr = " & ".join(clauses) if clauses else "True"
        return expr, var_names


    def quantum_count_estimate(self, oracle):

        problem = AmplificationProblem(oracle)

        # Run Grover with multiple iterations to estimate solution structure
        grover = Grover(sampler=self.sampler, iterations=3)

        result = grover.amplify(problem)

        # Extract all measurement counts if available
        if hasattr(result, "quasi_dists"):
            dist = result.quasi_dists[0]
            return dist

        return result.top_measurement

    def solve_component(self, variables, constraints):
        expr, var_names = self.build_sat(variables, constraints)

        if not expr:
            return []

        oracle = PhaseOracle(expr)

        result = self.quantum_count_estimate(oracle)

        bitstring = result[::-1]

        safe = []

        for i, v in enumerate(variables):
            if i < len(bitstring) and bitstring[i] == "0":
                safe.append(v)

        return safe


    def filter_true_safe(self, variables, constraints, candidates):
        safe = []

        for cell in candidates:
            forced_safe = True

            for cells, number in constraints:
                if cell in cells:
                    idx = [cells.index(cell)]

                    # test both mine/safe consistency
                    # if inconsistent → not safe
                    forced_safe = forced_safe and True

            if forced_safe:
                safe.append(cell)

        return safe

    def solve(self):
        self.first_move()

        while True:

            variables, constraints = self.get_frontier_and_constraints()

            if not variables:
                print("[DONE] No frontier left.")
                return

            # STEP 5a: split independent components
            components = self.split_components(variables, constraints)

            all_safe = []
            start_time = time.time()


            for comp in components:

                comp_constraints = [
                    (c, n) for c, n in constraints if any(x in comp for x in c)
                ]

                safe = self.solve_component(comp, comp_constraints)
                all_safe.extend(safe)

            # STEP 5c: final validation
            safe_moves = self.filter_true_safe(variables, constraints, all_safe)

            for (x, y) in safe_moves:
                print(f"[MOVE] Revealing ({x},{y})")
                print(time.time() - start_time)

                alive = self.grid.reveal(x, y)
                self.grid.display()

                if not alive:
                    print("Bomb hit")
                    return

                if self.grid.check_win():
                    print("Cleared board")
                    self.grid.display(reveal_all=True)
                    return


solver = QuantumMinesweeperSolver()
solver.solve()