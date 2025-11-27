#!/usr/bin/env python3

import curses
import sys
import time
import argparse
import re

# --- Map Class ---
class RobotMap:
    def __init__(self, filename):
        self.cells = []  # 2D array of cells (True if painted)
        self.walls_v = [] # Vertical walls
        self.walls_h = [] # Horizontal walls
        self.robot_pos = (0, 0)
        self.width = 0
        self.height = 0
        self.load_map(filename)

    def load_map(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            lines = [line.rstrip('\n') for line in f]

        # Determine logical dimensions
        # Map format:
        # +---+
        # | R |
        # +---+
        # Height in chars = 2 * logical_height + 1
        # Width in chars = 4 * logical_width + 1 (approx, assuming "+---")
        
        if not lines:
            raise ValueError("Empty map file")

        char_height = len(lines)
        char_width = len(lines[0])
        
        self.height = (char_height - 1) // 2
        self.width = (char_width - 1) // 4

        self.cells = [[False for _ in range(self.width)] for _ in range(self.height)]
        self.walls_v = [[False for _ in range(self.width + 1)] for _ in range(self.height)]
        self.walls_h = [[False for _ in range(self.width)] for _ in range(self.height + 1)]

        for y in range(self.height):
            for x in range(self.width):
                # Check robot position
                # Center of cell in char coords:
                # y_char = 2*y + 1
                # x_char = 4*x + 2
                cy = 2*y + 1
                cx = 4*x + 2
                if cx < len(lines[cy]) and lines[cy][cx] == 'R':
                    self.robot_pos = (x, y)

                # Check vertical wall to the left
                # Wall char at (cy, cx-2) -> (2*y+1, 4*x)
                wx = 4*x
                if wx < len(lines[cy]) and lines[cy][wx] == '|':
                    self.walls_v[y][x] = True
                
                # Check vertical wall to the right (last column)
                if x == self.width - 1:
                    wx_right = 4*(x+1)
                    if wx_right < len(lines[cy]) and lines[cy][wx_right] == '|':
                        self.walls_v[y][x+1] = True

                # Check horizontal wall above
                # Wall char at (cy-1, cx) -> (2*y, 4*x+2)
                wy = 2*y
                if wy < len(lines) and 4*x+2 < len(lines[wy]) and lines[wy][4*x+2] == '-':
                    self.walls_h[y][x] = True
                
                # Check horizontal wall below (last row)
                if y == self.height - 1:
                    wy_down = 2*(y+1)
                    if wy_down < len(lines) and 4*x+2 < len(lines[wy_down]) and lines[wy_down][4*x+2] == '-':
                        self.walls_h[y+1][x] = True

    def is_wall(self, x, y, direction):
        # direction: 0=up, 1=right, 2=down, 3=left
        if direction == 0: # Up
            return self.walls_h[y][x]
        elif direction == 1: # Right
            return self.walls_v[y][x+1]
        elif direction == 2: # Down
            return self.walls_h[y+1][x]
        elif direction == 3: # Left
            return self.walls_v[y][x]
        return False

    def paint(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = True

# --- Interpreter Class ---
class RobotInterpreter:
    def __init__(self, program_file, robot_map):
        self.map = robot_map
        self.lines = []
        self.pc = 0 # Program counter
        self.stack = [] # For loops and conditionals
        self.crashed = False
        self.finished = False
        self.error_msg = ""
        self.load_program(program_file)
        self.commands = self.parse_commands()

    def load_program(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            self.lines = [line.rstrip() for line in f]

    def parse_commands(self):
        # Simple parsing: map line number to command type and args
        parsed = []
        for i, line in enumerate(self.lines):
            line = line.strip()
            # Remove comments if any (not specified in spec but good practice)
            if '#' in line:
                line = line.split('#')[0].strip()
            
            if not line:
                parsed.append(('noop',))
                continue

            parts = line.split()
            cmd = parts[0].lower()

            if cmd in ['вверх', 'вниз', 'влево', 'вправо']:
                parsed.append(('move', cmd))
            elif cmd == 'закрасить':
                parsed.append(('paint',))
            elif cmd == 'если':
                # Format: если <condition> то
                condition = line[5:-3].strip() # remove 'если ' and ' то'
                parsed.append(('if', condition))
            elif cmd == 'все':
                parsed.append(('endif',))
            elif cmd == 'нц':
                # Format: нц пока <condition>
                if len(parts) > 2 and parts[1] == 'пока':
                    condition = line[8:].strip()
                    parsed.append(('while', condition))
                else:
                    parsed.append(('noop',)) # Should handle error
            elif cmd == 'кц':
                parsed.append(('endwhile',))
            else:
                parsed.append(('noop',)) # Unknown command or empty
        return parsed

    def check_condition(self, condition):
        # Condition parsing: (справа свободно) и (не снизу свободно)
        # Simplified: replace Russian terms with Python calls
        
        cond = condition.replace('сверху свободно', 'not self.map.is_wall(self.map.robot_pos[0], self.map.robot_pos[1], 0)')
        cond = cond.replace('справа свободно', 'not self.map.is_wall(self.map.robot_pos[0], self.map.robot_pos[1], 1)')
        cond = cond.replace('снизу свободно', 'not self.map.is_wall(self.map.robot_pos[0], self.map.robot_pos[1], 2)')
        cond = cond.replace('слева свободно', 'not self.map.is_wall(self.map.robot_pos[0], self.map.robot_pos[1], 3)')
        
        cond = cond.replace('и', ' and ')
        cond = cond.replace('или', ' or ')
        cond = cond.replace('не', ' not ')
        
        try:
            return eval(cond)
        except:
            self.error_msg = f"Error evaluating condition: {condition}"
            self.crashed = True
            return False

    def step(self):
        if self.finished or self.crashed:
            return

        if self.pc >= len(self.commands):
            self.finished = True
            return

        cmd_tuple = self.commands[self.pc]
        cmd = cmd_tuple[0]

        if cmd == 'noop':
            self.pc += 1
        elif cmd == 'move':
            direction_map = {'вверх': 0, 'вправо': 1, 'вниз': 2, 'влево': 3}
            direction = direction_map[cmd_tuple[1]]
            dx_map = {0: 0, 1: 1, 2: 0, 3: -1}
            dy_map = {0: -1, 1: 0, 2: 1, 3: 0}
            
            rx, ry = self.map.robot_pos
            if self.map.is_wall(rx, ry, direction):
                self.crashed = True
                self.error_msg = f"Crashed into wall moving {cmd_tuple[1]}!"
            else:
                self.map.robot_pos = (rx + dx_map[direction], ry + dy_map[direction])
                self.pc += 1
        elif cmd == 'paint':
            self.map.paint(*self.map.robot_pos)
            self.pc += 1
        elif cmd == 'if':
            condition = cmd_tuple[1]
            if self.check_condition(condition):
                self.pc += 1
            else:
                # Skip to matching 'все' (endif)
                # Need to handle nested blocks
                depth = 1
                scan_pc = self.pc + 1
                while scan_pc < len(self.commands):
                    scan_cmd = self.commands[scan_pc][0]
                    if scan_cmd == 'if':
                        depth += 1
                    elif scan_cmd == 'endif':
                        depth -= 1
                        if depth == 0:
                            self.pc = scan_pc + 1
                            return
                    scan_pc += 1
                self.crashed = True
                self.error_msg = "Missing 'все' for 'если'"

        elif cmd == 'endif':
            self.pc += 1
        
        elif cmd == 'while':
            condition = cmd_tuple[1]
            if self.check_condition(condition):
                self.stack.append(self.pc) # Push start of loop
                self.pc += 1
            else:
                # Skip to matching 'кц' (endwhile)
                depth = 1
                scan_pc = self.pc + 1
                while scan_pc < len(self.commands):
                    scan_cmd = self.commands[scan_pc][0]
                    if scan_cmd == 'while':
                        depth += 1
                    elif scan_cmd == 'endwhile':
                        depth -= 1
                        if depth == 0:
                            self.pc = scan_pc + 1
                            return
                    scan_pc += 1
                self.crashed = True
                self.error_msg = "Missing 'кц' for 'нц'"

        elif cmd == 'endwhile':
            if not self.stack:
                self.crashed = True
                self.error_msg = "Unexpected 'кц'"
            else:
                # Jump back to 'while' to re-evaluate condition
                self.pc = self.stack.pop()

# --- UI Class ---
class RobotUI:
    def __init__(self, stdscr, interpreter):
        self.stdscr = stdscr
        self.interpreter = interpreter
        self.setup_colors()
        self.height, self.width = stdscr.getmaxyx()
        self.code_win_width = min(40, self.width // 2)
        self.code_win = curses.newwin(self.height - 2, self.code_win_width, 0, 0)
        self.map_win = curses.newwin(self.height - 2, self.width - self.code_win_width, 0, self.code_win_width)
        self.status_win = curses.newwin(2, self.width, self.height - 2, 0)
        self.status_win.keypad(True) # Enable special keys for status window

    def get_input(self):
        return self.status_win.getch()

    def set_nodelay(self, flag):
        self.status_win.nodelay(flag)

    def setup_colors(self):
        curses.start_color()
        curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_BLACK) # Default
        curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_CYAN) # Highlight code
        curses.init_pair(3, curses.COLOR_GREEN, curses.COLOR_BLACK) # Robot
        curses.init_pair(4, curses.COLOR_YELLOW, curses.COLOR_BLACK) # Wall
        curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_BLUE) # Painted cell
        curses.init_pair(6, curses.COLOR_RED, curses.COLOR_BLACK) # Error

    def draw_code(self):
        self.code_win.erase()
        # Draw border manually with ASCII
        self.code_win.border('|', '|', '-', '-', '+', '+', '+', '+')
        self.code_win.addstr(0, 2, " Program ")
        
        start_line = max(0, self.interpreter.pc - (self.height - 4) // 2)
        
        for i, line in enumerate(self.interpreter.lines[start_line:]):
            idx = start_line + i
            if idx >= len(self.interpreter.lines): break
            if i >= self.height - 4: break
            
            style = curses.color_pair(1)
            if idx == self.interpreter.pc:
                style = curses.color_pair(2) | curses.A_BOLD
            
            # Truncate line to fit
            display_line = line[:self.code_win_width - 4]
            self.code_win.addstr(i + 1, 2, display_line, style)
        
        self.code_win.refresh()

    def draw_map(self):
        self.map_win.erase()
        # Draw border manually with ASCII to avoid ACS issues
        self.map_win.border('|', '|', '-', '-', '+', '+', '+', '+')
        self.map_win.addstr(0, 2, " Map ")
        
        rmap = self.interpreter.map
        
        for y in range(rmap.height):
            for x in range(rmap.width):
                # Draw cell content
                screen_y = y * 2 + 1
                screen_x = x * 4 + 2
                
                if screen_y >= self.height - 4 or screen_x >= self.width - self.code_win_width - 4:
                    continue

                # Draw painted cell
                if rmap.cells[y][x]:
                    self.map_win.addstr(screen_y, screen_x, " . ", curses.color_pair(5))
                
                # Draw Robot
                if (x, y) == rmap.robot_pos:
                    self.map_win.addstr(screen_y, screen_x, " R ", curses.color_pair(3) | curses.A_BOLD)

                # Draw Walls
                # Top
                if rmap.walls_h[y][x]:
                    self.map_win.addstr(screen_y - 1, screen_x - 1, "---", curses.color_pair(4))
                # Bottom
                if rmap.walls_h[y+1][x]:
                    self.map_win.addstr(screen_y + 1, screen_x - 1, "---", curses.color_pair(4))
                # Left
                if rmap.walls_v[y][x]:
                    self.map_win.addstr(screen_y, screen_x - 2, "|", curses.color_pair(4))
                # Right
                if rmap.walls_v[y][x+1]:
                    self.map_win.addstr(screen_y, screen_x + 2, "|", curses.color_pair(4))
                
                # Corners - Use addstr instead of addch to avoid potential encoding issues
                self.map_win.addstr(screen_y - 1, screen_x - 2, "+", curses.color_pair(4))
                self.map_win.addstr(screen_y - 1, screen_x + 2, "+", curses.color_pair(4))
                self.map_win.addstr(screen_y + 1, screen_x - 2, "+", curses.color_pair(4))
                self.map_win.addstr(screen_y + 1, screen_x + 2, "+", curses.color_pair(4))

        self.map_win.refresh()

    def draw_status(self):
        self.status_win.erase()
        status_text = f"Pos: {self.interpreter.map.robot_pos} | PC: {self.interpreter.pc}"
        if self.interpreter.crashed:
            status_text += f" | CRASHED: {self.interpreter.error_msg}"
            style = curses.color_pair(6) | curses.A_BOLD
        elif self.interpreter.finished:
            status_text += " | FINISHED"
            style = curses.color_pair(3) | curses.A_BOLD
        else:
            status_text += " | RUNNING"
            style = curses.color_pair(1)
            
        self.status_win.addstr(0, 0, status_text, style)
        self.status_win.addstr(1, 0, "Press 'q' to quit, 'n' for next step, 'r' to run", curses.color_pair(1))
        self.status_win.refresh()

def main(stdscr):
    parser = argparse.ArgumentParser(description='Robot Environment')
    parser.add_argument('program', help='Robot program file (.rob)')
    parser.add_argument('map', help='Map file (.txt)')
    args = parser.parse_args()

    try:
        rmap = RobotMap(args.map)
        interpreter = RobotInterpreter(args.program, rmap)
        ui = RobotUI(stdscr, interpreter)
    except Exception as e:
        curses.endwin()
        print(f"Error loading files: {e}")
        return

    curses.curs_set(0) # Hide cursor
    
    auto_run = False
    
    while True:
        ui.draw_code()
        ui.draw_map()
        ui.draw_status()
        
        if auto_run and not interpreter.crashed and not interpreter.finished:
            time.sleep(0.2)
            interpreter.step()
            # Check for key press to stop auto run (non-blocking)
            ui.set_nodelay(True)
            key = ui.get_input()
            if key != -1:
                if key == ord('q'):
                    break
                elif key == ord('s'): # Stop
                    auto_run = False
            ui.set_nodelay(False)
            continue

        key = ui.get_input()
        
        if key == ord('q'):
            break
        elif key == ord('n'):
            interpreter.step()
        elif key == ord('r'):
            auto_run = True

if __name__ == '__main__':
    curses.wrapper(main)
