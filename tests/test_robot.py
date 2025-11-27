
import unittest
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from robot_env import RobotMap, RobotInterpreter

class TestRobotEnvironment(unittest.TestCase):
    def test_map_loading(self):
        # Create a temporary map file
        with open('test_map.txt', 'w') as f:
            f.write("+---+\n")
            f.write("| R |\n")
            f.write("+---+\n")
        
        rmap = RobotMap('test_map.txt')
        self.assertEqual(rmap.width, 1)
        self.assertEqual(rmap.height, 1)
        self.assertEqual(rmap.robot_pos, (0, 0))
        self.assertTrue(rmap.walls_v[0][0]) # Left wall
        self.assertTrue(rmap.walls_v[0][1]) # Right wall
        self.assertTrue(rmap.walls_h[0][0]) # Top wall
        self.assertTrue(rmap.walls_h[1][0]) # Bottom wall

    def tearDown(self):
        import os
        files = [
            'test_map.txt', 'test_map_move.txt', 'test_map_crash.txt', 'test_map_loop.txt',
            'test_prog_move.rob', 'test_prog_crash.rob', 'test_prog_loop.rob'
        ]
        for f in files:
            if os.path.exists(f):
                os.remove(f)

    def test_interpreter_move(self):
        # Map: 2x1, R at (0,0), open to right
        with open('test_map_move.txt', 'w') as f:
            f.write("+---+---+\n")
            f.write("| R     |\n")
            f.write("+---+---+\n")
        
        # Program: move right
        with open('test_prog_move.rob', 'w') as f:
            f.write("вправо\n")

        rmap = RobotMap('test_map_move.txt')
        interpreter = RobotInterpreter('test_prog_move.rob', rmap)
        
        interpreter.step()
        self.assertEqual(rmap.robot_pos, (1, 0))
        self.assertFalse(interpreter.crashed)

    def test_interpreter_crash(self):
        # Map: 1x1 enclosed
        with open('test_map_crash.txt', 'w') as f:
            f.write("+---+\n")
            f.write("| R |\n")
            f.write("+---+\n")
        
        # Program: move right (into wall)
        with open('test_prog_crash.rob', 'w') as f:
            f.write("вправо\n")

        rmap = RobotMap('test_map_crash.txt')
        interpreter = RobotInterpreter('test_prog_crash.rob', rmap)
        
        interpreter.step()
        self.assertTrue(interpreter.crashed)

    def test_interpreter_loop(self):
        # Map: 3x1, R at (0,0)
        with open('test_map_loop.txt', 'w') as f:
            f.write("+---+---+---+\n")
            f.write("| R         |\n")
            f.write("+---+---+---+\n")
        
        # Program: while right is free, move right
        with open('test_prog_loop.rob', 'w') as f:
            f.write("нц пока справа свободно\n")
            f.write("вправо\n")
            f.write("кц\n")

        rmap = RobotMap('test_map_loop.txt')
        interpreter = RobotInterpreter('test_prog_loop.rob', rmap)
        
        # Run until finished
        steps = 0
        while not interpreter.finished and not interpreter.crashed and steps < 100:
            interpreter.step()
            steps += 1
            
        self.assertEqual(rmap.robot_pos, (2, 0))
        self.assertFalse(interpreter.crashed)

if __name__ == '__main__':
    unittest.main()
