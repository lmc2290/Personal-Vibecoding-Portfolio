"""
Maze Module

This module defines the Maze class for maze generation and navigation.
"""

import random
import math
from typing import List, Tuple, Set
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import unary_union, linemerge
import matplotlib.pyplot as plt
import matplotlib.patches as patches


class Maze:
    """
    Maze class for generating and managing maze structures.
    
    Attributes:
        rows (int): Number of horizontal cells
        cols (int): Number of vertical cells
        walls (List[LineString]): List of wall segments
        merged_walls (List[LineString]): List of merged wall segments
        entrances (List[LineString]): List of entrance/exit segments
    """
    
    def __init__(self, rows: int, cols: int):
        """
        Initialize the maze with specified dimensions.
        
        Args:
            rows (int): Number of horizontal cells
            cols (int): Number of vertical cells
        """
        self.rows = rows
        self.cols = cols
        self.walls: List[LineString] = []
        self._init_full_walls()
        self.merged_walls: List[LineString] = []
        self.entrances: List[LineString] = []
    
    def _init_full_walls(self):
        """
        Initialize all cell edges as wall segments of length 1.
        Creates a complete grid of walls before maze generation.
        """
        # Vertical walls: x from 0..rows, y from 0..cols-1
        for x in range(self.rows + 1):
            for y in range(self.cols):
                self.walls.append(LineString([(x, y), (x, y + 1)]))
        
        # Horizontal walls: y from 0..cols, x from 0..rows-1
        for y in range(self.cols + 1):
            for x in range(self.rows):
                self.walls.append(LineString([(x, y), (x + 1, y)]))

    def _remove_wall(self, c1: Tuple[int, int], c2: Tuple[int, int]):
        """
        Remove the wall segment connecting cells c1 and c2.
        
        Args:
            c1 (Tuple[int, int]): First cell coordinates
            c2 (Tuple[int, int]): Second cell coordinates
        """
        target = LineString([c1, c2])
        # Find and remove the geometrically equal wall segment
        for w in self.walls:
            if w.equals(target):
                self.walls.remove(w)
                return
        print(f"Warning: Wall not found between {c1} and {c2}")
    
    def get_walls_from_list(self, walls_dict: list):
        """
        Load wall segments from a dictionary list.
        
        Args:
            walls_dict (list): List of wall dictionaries with 'start' and 'end' keys
        """
        self.merged_walls = []
        for wall in walls_dict:
            start_x, start_y = wall["start"][0], wall["start"][1]
            end_x, end_y = wall["end"][0], wall["end"][1]
            self.merged_walls.append(LineString([(start_x, start_y), (end_x, end_y)]))
        self.separate_wall()
        self.get_entrances()

    def generate(self, start: Tuple[int, int] = (0, 0)):
        """
        Generate maze paths using DFS (Depth-First Search) with backtracking.
        
        Args:
            start (Tuple[int, int]): Starting cell coordinates (default: (0,0))
        """
        visited: Set[Tuple[int, int]] = set()
        available: List[Tuple[int, int]] = list()
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        
        max_cnt = self.rows * self.cols
        
        def in_bounds(x: int, y: int) -> bool:
            """Check if coordinates are within maze bounds."""
            return 0 <= x < self.rows and 0 <= y < self.cols
        
        visited.add(start)
        available.append(start)
        
        while len(visited) < max_cnt:
            random_block = random.choice(available)
            x, y = random_block
            dx, dy = random.choice(dirs)
            nx = x + dx
            ny = y + dy
            
            if (not in_bounds(nx, ny)) or ((nx, ny) in visited):
                continue
            
            # Convert cell coordinates to wall edge coordinates
            bx1 = int(round(0.4 + x + dx * 0.5))
            by1 = int(round(0.4 + y + dy * 0.5))
            bx2 = int(round(0.6 + x + dx * 0.5))
            by2 = int(round(0.6 + y + dy * 0.5))
            
            self._remove_wall((bx1, by1), (bx2, by2))
            
            visited.add((nx, ny))
            available.append((nx, ny))
            
            # Check if current cell has unvisited neighbors
            has_unvisited = False
            for dx, dy in dirs:
                nx = x + dx
                ny = y + dy
                if not in_bounds(nx, ny):
                    continue
                if (nx, ny) not in visited:
                    has_unvisited = True
                    break
            
            if not has_unvisited:
                available.remove(random_block)
        
        # Create entrance and exit on top and bottom boundaries
        # Remove a random wall on top boundary (y=0) as entrance
        entrance_x = random.randint(0, self.rows - 1)
        self._remove_wall((entrance_x, 0), (entrance_x + 1, 0))
        
        # Remove a random wall on bottom boundary (y=cols) as exit
        exit_x = random.randint(0, self.rows - 1)
        self._remove_wall((exit_x, self.cols), (exit_x + 1, self.cols))

    def merge_walls(self):
        """
        Merge wall segments on the same straight line.
        Only merges horizontal segments with same y and vertical segments with same x.
        """
        # Group storage: {y: [(x_start, x_end), ...]} and {x: [(y_start, y_end), ...]}
        horiz = {}
        vert = {}
        
        for w in self.walls:
            x0, y0 = w.coords[0]
            x1, y1 = w.coords[-1]
            if y0 == y1:
                y = y0
                xs = sorted([x0, x1])
                horiz.setdefault(y, []).append((xs[0], xs[1]))
            elif x0 == x1:
                x = x0
                ys = sorted([y0, y1])
                vert.setdefault(x, []).append((ys[0], ys[1]))
            else:
                # Non-axis-aligned segments are kept as is
                horiz.setdefault(None, []).append((w,))
        
        def _merge_intervals(intervals):
            """Merge overlapping or adjacent intervals."""
            intervals.sort(key=lambda t: t[0])
            merged = []
            cur_start, cur_end = intervals[0]
            for s, e in intervals[1:]:
                if s <= cur_end:  # Overlapping or adjacent
                    cur_end = max(cur_end, e)
                else:
                    merged.append((cur_start, cur_end))
                    cur_start, cur_end = s, e
            merged.append((cur_start, cur_end))
            return merged
        
        new_walls = []
        
        # Merge horizontal segments
        for y, segs in horiz.items():
            if y is None:
                # Non-axis-aligned segments, keep as is
                for (w,) in segs:
                    new_walls.append(w)
                continue
            for x0, x1 in _merge_intervals(segs):
                new_walls.append(LineString([(x0, y), (x1, y)]))
        
        # Merge vertical segments
        for x, segs in vert.items():
            for y0, y1 in _merge_intervals(segs):
                new_walls.append(LineString([(x, y0), (x, y1)]))
        
        self.merged_walls = new_walls

    def separate_wall(self):
        """
        Separate merged wall segments back into unit-length segments.
        Converts long wall segments into individual unit segments.
        """
        self.walls = []
        for w in self.merged_walls:
            x0, y0 = w.coords[0]
            x1, y1 = w.coords[-1]
            
            # Vertical wall (same x coordinate)
            if int(x0) == int(x1):
                if y0 > y1:
                    y0, y1 = y1, y0  # Swap if needed
                for y in range(int(y0), int(y1)):
                    self.walls.append(LineString([(x0, y), (x1, y + 1)]))
            
            # Horizontal wall (same y coordinate)
            if int(y0) == int(y1):
                if x0 > x1:
                    x0, x1 = x1, x0  # Swap if needed
                for x in range(int(x0), int(x1)):
                    self.walls.append(LineString([(x, y0), (x + 1, y1)]))

    def print_maze(self):
        """
        Print the entire maze in ASCII format to console.
        
        Symbols:
            '+' : Grid point
            '---' : Horizontal wall
            '|' : Vertical wall
            ' ' : Passage
        """
        wall_set = set(self.walls)
        for x in range(0, self.rows + 1):
            line = "+"
            for y in range(0, self.cols):
                if LineString([(x, y), (x, y + 1)]) in wall_set:
                    line += "---+"
                else:
                    line += "   +"
            print(line)
            
            line = ""
            if x != self.rows:
                for y in range(0, self.cols + 1):
                    if LineString([(x, y), (x + 1, y)]) in wall_set:
                        line += "|   "
                    else:
                        line += "    "
                print(line)

    def get_dis(self, pos_x: float, pos_y: float, angle: int, max_dis: int):
        """
        Get distance to nearest wall in a specific direction.
        
        Args:
            pos_x (float): Current X position
            pos_y (float): Current Y position
            angle (int): Scan angle in degrees
            max_dis (int): Maximum detection distance in mm
            
        Returns:
            int: Distance to nearest wall in mm, or 0 if no wall detected
        """
        radians = math.radians(angle)
        x0 = pos_x
        y0 = pos_y
        x1 = 10.0 * max(self.rows, self.cols) * math.cos(radians) + x0
        y1 = 10.0 * max(self.rows, self.cols) * math.sin(radians) + y0
        line = LineString([(x0, y0), (x1, y1)])
        
        dist = max_dis
        p = Point(x0, y0)
        
        for l in self.merged_walls:
            intersection = line.intersection(l)
            if not intersection.is_empty:
                dist = min(dist, int(1000 * intersection.distance(p)))
        
        if dist == max_dis:
            dist = 0
        
        return dist
    
    def get_all_dis(self, pos_x: float, pos_y: float, angle: int, max_dis: int):
        """
        Get distances to walls in all 360 degrees around current position.
        
        Args:
            pos_x (float): Current X position
            pos_y (float): Current Y position
            angle (int): Robot's current orientation in degrees
            max_dis (int): Maximum detection distance in mm
            
        Returns:
            list: List of 360 distances (one per degree) in mm
        """
        scan = [0] * 360
        for an in range(0, 360):
            ang = (an + angle) % 360
            scan[an] = self.get_dis(pos_x, pos_y, ang, max_dis)
        return scan

    def get_entrances(self) -> List[Tuple[Tuple[int, int], Tuple[int, int], str]]:
        """
        Get all entrance/exit positions in the maze.
        
        Traverses all boundary walls and identifies removed walls as entrances.
        
        Returns:
            List of entrance/exit LineStrings at maze boundaries.
            Boundaries can be: 'top', 'bottom', 'left', or 'right'
        """
        self.entrances = []
        wall_set = set(self.walls)
        
        # Check top boundary (y=0)
        for x in range(self.rows):
            wall = LineString([(x, 0), (x + 1, 0)])
            if wall not in wall_set:
                self.entrances.append(LineString([(x, 0), (x + 1, 0)]))
        
        # Check bottom boundary (y=cols)
        for x in range(self.rows):
            wall = LineString([(x, self.cols), (x + 1, self.cols)])
            if wall not in wall_set:
                self.entrances.append(LineString([(x, self.cols), (x + 1, self.cols)]))
        
        # Check left boundary (x=0)
        for y in range(self.cols):
            wall = LineString([(0, y), (0, y + 1)])
            if wall not in wall_set:
                self.entrances.append(LineString([(0, y), (0, y + 1)]))
        
        # Check right boundary (x=rows)
        for y in range(self.cols):
            wall = LineString([(self.rows, y), (self.rows, y + 1)])
            if wall not in wall_set:
                self.entrances.append(LineString([(self.rows, y), (self.rows, y + 1)]))
        

    def plot_maze(self):
        """
        Plot the maze using matplotlib with entrances marked in special color.
        """
        fig, ax = plt.subplots(1, 1, figsize=(10, 10))
        
        # Draw walls (black)
        for wall in self.merged_walls:
            x_coords = [coord[0] for coord in wall.coords]
            y_coords = [coord[1] for coord in wall.coords]
            ax.plot(x_coords, y_coords, 'k-', linewidth=2, color='black')
        
        # Draw entrances/exits (red thick lines)
        for entrance in self.entrances:
            x_coords = [coord[0] for coord in entrance.coords]
            y_coords = [coord[1] for coord in entrance.coords]
            ax.plot(x_coords, y_coords, 'r-', linewidth=4, color='red', 
                   label='Entrance')
        
        # Set axis limits and properties
        ax.set_xlim(-0.5, self.rows + 0.5)
        ax.set_ylim(-0.5, self.cols + 0.5)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_title(f'Maze ({self.rows}x{self.cols})')
        
        plt.tight_layout()
        plt.show()


if __name__ == "__main__":
    # Example usage
    maze = Maze(10, 10)
    maze.generate()
    maze.merge_walls()
    maze.print_maze()
    maze.get_entrances()
    maze.plot_maze()
    