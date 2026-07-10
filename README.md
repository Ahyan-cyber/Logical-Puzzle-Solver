# SAT-Based Solvers: Sudoku & Sokoban 🧩🤖

This repository features functional, pure propositional-logic-based solvers for **Sudoku** and the **Sokoban** puzzle game using Python and the **PySAT** library. Both components reduce the search space and game rules entirely into Conjunctive Normal Form (CNF) formulas, using modern SAT engines to solve the problems with mathematical certainty.

---

## 📂 Repository Structure

```text
├── sudoku_solver.py      # Sudoku solver function using PySAT (Glucose 3 backend)
├── sokoban_solver.py    # Sokoban puzzle encoder, decoder, and solver classes
└── README.md            # Project documentation
