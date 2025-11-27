# Robot Environment

A Python console-based environment for executing programs written in a specific formal language for a robot.

## Description

This project implements a robot that moves in a grid-based labyrinth. The robot can move, paint cells, and sense walls. It is controlled by a custom interpreted language supporting loops and conditionals.

## Installation

1.  Ensure you have Python 3 installed.
2.  Clone the repository.

## Usage

Run the program with a robot program file and a map file:

```bash
python3 robot_env.py programs/task1.rob maps/test_map.txt
```

### Controls

-   **n**: Execute next step
-   **r**: Run automatically
-   **s**: Stop auto-run
-   **q**: Quit

## Testing

To run the tests:

```bash
python3 -m unittest discover tests
```
