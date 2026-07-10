"""
sudoku_solver.py

Implement the function `solve_sudoku(grid: List[List[int]]) -> List[List[int]]` using a SAT solver from PySAT.
"""

from pysat.formula import CNF
from pysat.solvers import Solver
from typing import List

def var(r, c, n):
    return 100*r + 10*c + n

def solve_sudoku(grid: List[List[int]]) -> List[List[int]]:
    """Solves a Sudoku puzzle using a SAT solver. Input is a 2D grid with 0s for blanks."""

    # TODO: implement encoding and solving using PySAT
    cnf = CNF()

    #Every cell has all the elements exactly once
    # At least one number in each cell
    for r in range(1, 10):
        for c in range(1, 10):
            clause = []
            for n in range(1, 10):
                clause.append(var(r, c, n)) #"OR" for every n
            cnf.append(clause) #"AND" for rows and columns
            
    # At least one number in each cell
            for n1 in range(1, 10):
                for n2 in range(n1+1, 10):
                    cnf.append([-var(r, c, n1), -var(r, c, n2)])

    #Every row has all the elements exactly once
    for r in range(1, 10):
        for n in range(1, 10):
            clause = []
            for c in range(1, 10):
                clause.append(var(r, c, n))
            cnf.append(clause)

            for c1 in range(1, 10):
                for c2 in range(c1+1, 10):
                    cnf.append([-var(r, c1, n), -var(r, c2, n)])

    #Every column has all the elements exactly once
    for c in range(1, 10):
        for n in range(1, 10):
            clause = []
            for r in range(1, 10):
                clause.append(var(r, c, n))
            cnf.append(clause)

            for r1 in range(1, 10):
                for r2 in range(r1+1, 10):
                    cnf.append([-var(r1, c, n), -var(r2, c, n)])

    #Every 3x3 sub-grid has all the elements exactly once
    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(1, 4):
            for c in range(1, 4):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(1, 4):
            for c in range(4, 7):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(1, 4):
            for c in range(7, 10):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(4, 7):
            for c in range(1, 4):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(4, 7):
            for c in range(4, 7):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(4, 7):
            for c in range(7, 10):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(7 ,10):
            for c in range(1, 4):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(7, 10):
            for c in range(4, 7):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for n in range(1, 10):
        cells = []
        clause = []
        for r in range(7, 10):
            for c in range(7, 10):
                clause.append(var(r, c, n))
                cells.append(var(r, c, n))
        cnf.append(clause)

        for i in range(0, len(cells)):
            for j in range(i+1, len(cells)):
                cnf.append([-cells[i], -cells[j]])

    for r in range(1, 10):
        for c in range(1 ,10):
            if (grid[r-1][c-1] != 0):
                cnf.append([var(r, c, grid[r-1][c-1])])

    with Solver(name='glucose3') as solver:
        solver.append_formula(cnf.clauses)
        if solver.solve():
            model = solver.get_model()
            solved_grid = [[0 for _ in range(9)] for _ in range(9)]
            for val in model:
                if val > 0:  # Only positive literals
                    v = val
                    r = v // 100
                    c = (v // 10) % 10
                    n = v % 10
                    if 1 <= r <= 9 and 1 <= c <= 9 and 1 <= n <= 9:
                        solved_grid[r-1][c-1] = n

            return solved_grid   # ✅ Return grid instead of "SAT"
        else:
            return []  # No solution