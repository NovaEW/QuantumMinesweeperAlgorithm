from itertools import combinations
import time
import minesweeper
import random


class SATMinesweeperSolver:

    def __init__(self, grid):
        self.grid = grid
        self.flags = set()

    def hidden_cells(self):
        return [(s.x, s.y) for s in self.grid.spaces.values()
                if not s.revealed and (s.x, s.y) not in self.flags]

    def revealed_cells(self):
        return [s for s in self.grid.spaces.values() if s.revealed]

    def constraints(self):
        cons = []

        for space in self.revealed_cells():

            neighbors = []
            flagged = 0

            for n in space.neighbors:
                coord = (n.x, n.y)

                if coord in self.flags:
                    flagged += 1
                elif not n.revealed:
                    neighbors.append(coord)

            remaining = space.adjacent_bombs - flagged

            if neighbors:
                cons.append((neighbors, remaining))

        return cons

    def frontier(self):
        frontier = set()

        for cells, _ in self.constraints():
            frontier.update(cells)

        return list(frontier)

    def all_solutions(self):

        constraints = self.constraints()
        frontier = self.frontier()

        solutions = []

        for r in range(len(frontier) + 1):

            for combo in combinations(frontier, r):

                bombs = set(combo)
                valid = True

                for cells, count in constraints:

                    bomb_count = len(bombs & set(cells))

                    if bomb_count != count:
                        valid = False
                        break

                if valid:
                    solutions.append(bombs)

        return frontier, solutions

    def deduce(self):

        frontier, solutions = self.all_solutions()

        if not solutions:
            return set(), set()

        safe = set(frontier)
        bombs = set(frontier)

        for sol in solutions:

            bombs &= sol
            safe &= set(frontier) - sol

        return safe, bombs

    def probability_guess(self):

        frontier, solutions = self.all_solutions()

        if not frontier:
            return random.choice(self.hidden_cells())

        counts = {c: 0 for c in frontier}

        for sol in solutions:
            for c in sol:
                counts[c] += 1

        total = len(solutions)

        probs = {c: counts[c] / total for c in frontier}

        return min(probs, key=probs.get)

    def next_move(self):

        safe, bombs = self.deduce()

        if safe:
            return safe.pop(), "reveal"

        if bombs:
            b = bombs.pop()
            self.flags.add(b)
            return b, "flag"

        guess = self.probability_guess()
        return guess, "reveal"


def auto_play():

    grid = minesweeper.load_saved_board("MediumBoards/Medium4")
    solver = SATMinesweeperSolver(grid)

    start = time.time()
    first = (random.randint(0, grid.width - 1), random.randint(0, grid.height - 1))
    grid.reveal(*first)

    while True:

        grid.display()

        move, action = solver.next_move()
        x, y = move

        if action == "flag":
            continue

        alive = grid.reveal(x, y)
        print("Run time:", flush=True)
        print(time.time()-start)
        print("Frontier Size:", flush=True)
        print(len(solver.frontier()))

        if not alive:
            print("Solver hit a bomb.", flush=True)
            print(time.time()-start)
            grid.display(reveal_all=True)
            break

        if grid.check_win():
            print("Solver won!", flush=True)
            print(time.time()-start)
            grid.display(reveal_all=True)
            break


if __name__ == "__main__":
    auto_play()