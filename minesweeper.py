import random
import json
import os


class Space:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.is_bomb = False
        self.revealed = False
        self.neighbors = []
        self.adjacent_bombs = 0
    def add_neighbor(self, neighbor):
        self.neighbors.append(neighbor)

    def calculate_adjacent_bombs(self):
        self.adjacent_bombs = sum(1 for n in self.neighbors if n.is_bomb)

    def reveal(self):
        if self.revealed:
            return
        self.revealed = True

        if self.adjacent_bombs == 0 and not self.is_bomb:
            for neighbor in self.neighbors:
                if not neighbor.revealed:
                    neighbor.reveal()


class Grid:
    def __init__(self, width, height, bomb_count):
        self.width = width
        self.height = height
        self.bomb_count = bomb_count
        self.spaces = {}
        self.first_click_done = False
        self.safe_first_click = None


        self._create_grid()
        self._connect_neighbors()

    def _create_grid(self):
        for x in range(self.width):
            for y in range(self.height):
                self.spaces[(x, y)] = Space(x, y)

    def _connect_neighbors(self):
        for (x, y), space in self.spaces.items():
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if (nx, ny) in self.spaces:
                        space.add_neighbor(self.spaces[(nx, ny)])

    def _place_bombs(self, safe_coord):
        # Exclude first click and its neighbors from bomb placement
        safe_spaces = {safe_coord}
        safe_spaces.update((n.x, n.y) for n in self.spaces[safe_coord].neighbors)

        valid_coords = [coord for coord in self.spaces if coord not in safe_spaces]

        if self.bomb_count > len(valid_coords):
            raise ValueError("Too many bombs for safe first-click rules.")

        bombs = random.sample(valid_coords, self.bomb_count)

        for coord in bombs:
            self.spaces[coord].is_bomb = True

        self._calculate_numbers()

    def _calculate_numbers(self):
        for space in self.spaces.values():
            space.calculate_adjacent_bombs()

    def reveal(self, x, y):
        if (x, y) not in self.spaces:
            print("Invalid coordinates.", flush=True)
            return True

        if not self.first_click_done:
            self._place_bombs((x, y))
            self.first_click_done = True

        space = self.spaces[(x, y)]
        space.reveal()

        if space.is_bomb:
            return False

        return True

    def display(self, reveal_all=False):
        print("\n   " + " ".join(str(x) for x in range(self.width)), flush=True)
        print("  " + "--" * self.width, flush=True)

        for y in range(self.height):
            row = [str(y) + " |"]
            for x in range(self.width):
                space = self.spaces[(x, y)]
                if reveal_all:
                    if space.is_bomb:
                        row.append("*")
                    else:
                        row.append(str(space.adjacent_bombs))
                else:
                    if not space.revealed:
                        row.append(".")
                    elif space.is_bomb:
                        row.append("*")
                    else:
                        row.append(str(space.adjacent_bombs))
            print(" ".join(row), flush=True)
        print("", flush=True)

    def check_win(self):
        for space in self.spaces.values():
            if not space.is_bomb and not space.revealed:
                return False
        return True

    # =========================
    # BOARD-ONLY SAVE / LOAD
    # =========================

    def generate_board_now(self):
        """
        Force-generate a board immediately (without waiting for first click).
        This is useful if you want to save a reusable board layout.
        """
        if self.first_click_done:
            return

        all_coords = list(self.spaces.keys())

        if self.bomb_count > len(all_coords):
            raise ValueError("Too many bombs for this board.")

        bombs = random.sample(all_coords, self.bomb_count)

        for coord in bombs:
            self.spaces[coord].is_bomb = True

        self._calculate_numbers()
        self.first_click_done = True

    def generate_board_with_safe_first_click(self, safe_x, safe_y):
        if self.first_click_done:
            return
        self._place_bombs((safe_x, safe_y))
        self.first_click_done = True
        self.safe_first_click = (safe_x, safe_y)

    def save_board(self, filename, safe_x=0, safe_y=0):
        """
        Save ONLY the board layout (bomb positions), not revealed cells or moves.
        """
        if not self.first_click_done:
            self.generate_board_with_safe_first_click(safe_x, safe_y)

        bomb_positions = [
            [x, y]
            for (x, y), space in self.spaces.items()
            if space.is_bomb
        ]

        data = {
            "width": self.width,
            "height": self.height,
            "bomb_count": self.bomb_count,
            "bomb_positions": bomb_positions,
            "safe_first_click": list(self.safe_first_click) if self.safe_first_click else None

        }

        with open(filename, "w") as f:
            json.dump(data, f, indent=4)

        print(f"Board layout saved to '{filename}'.")

    @classmethod
    def load_board(cls, filename):
        """
        Load a board layout and create a fresh game with the same bomb positions.
        No revealed cells are restored.
        """
        if not os.path.exists(filename):
            print(f"File '{filename}' not found.")
            return None

        try:
            with open(filename, "r") as f:
                data = json.load(f)

            width = data["width"]
            height = data["height"]
            bomb_count = data["bomb_count"]
            bomb_positions = data["bomb_positions"]

            grid = cls(width, height, bomb_count)
            safe_first_click = data.get("safe_first_click")

            # Clear any bombs just in case
            for space in grid.spaces.values():
                space.is_bomb = False
                space.revealed = False

            # Set bombs from saved layout
            for x, y in bomb_positions:
                grid.spaces[(x, y)].is_bomb = True

            grid._calculate_numbers()
            grid.first_click_done = True

            if safe_first_click is not None:
                grid.safe_first_click = tuple(safe_first_click)

            # Important: bombs are already fixed, so do not place them again on first click
            grid.first_click_done = True

            print(f"Board layout loaded from '{filename}'.")
            return grid

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
            print(f"Failed to load board: {e}")
            return None


def create_new_game():
    width = int(input("Width: "))
    height = int(input("Height: "))
    bombs = int(input("Number of bombs: "))

    if bombs >= width * height:
        print("Too many bombs!")
        return None

    return Grid(width, height, bombs)


def load_saved_board(filename):
    return Grid.load_board(filename)


def play():
    print("1. New random game")
    print("2. Load saved board layout")
    choice = input("Choose an option: ").strip()

    if choice == "1":
        grid = create_new_game()
        if grid is None:
            return
    elif choice == "2":
        grid = load_saved_board()
        if grid is None:
            return
    else:
        print("Invalid choice.")
        return

    while True:
        grid.display()
        print("Enter coordinates like: x y")
        print("Commands: saveboard, quit")

        user_input = input("Your move: ").strip().lower()

        if user_input == "quit":
            print("Goodbye!")
            break

        if user_input == "saveboard":
            filename = input("Enter filename to save board: ").strip()
            grid.save_board(filename)
            continue

        parts = user_input.split()
        if len(parts) != 2:
            print("Please enter coordinates as: x y")
            continue

        try:
            x = int(parts[0])
            y = int(parts[1])
        except ValueError:
            print("Please enter valid integers.")
            continue

        alive = grid.reveal(x, y)

        if not alive:
            print("\nBOOM! You hit a bomb!")
            grid.display(reveal_all=True)
            break

        if grid.check_win():
            print("\nCongratulations! You cleared the board!")
            grid.display(reveal_all=True)
            break


if __name__ == "__main__":
    play()