[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/karmilanerila/makefun-sliding-15-puzzle-blitz-0622/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/karmilanerila/makefun-sliding-15-puzzle-blitz-0622/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

# Sliding 15-Puzzle Blitz: Fastest Solver

Exact optimal solver for the make.fun Sliding 15-Puzzle Blitz bounty.

## Method

A* search proving each answer optimal, guided by disjoint additive
pattern databases for the tile groups {1,2,3,4,8}, {5,6,7,9,10} and
{11,12,13,14,15}. Groups 1 and 3 are blank-aware; group 2 is
blankless. Tables store capped residuals over Manhattan distance at
2 bits per entry (`tables.txt`, lzma + base64). The same tables are
read a second time on the transposed board and the heuristic is the
max of the two readings. Easy boards are solved with a table-free
Manhattan A* under an expansion cap, falling back to the pattern
databases when the cap is exceeded.

## Run

Reads the single `.in` file in `/input` (or `$MAKEFUN_INPUT_DIR`) and
writes optimal move counts, one per board, to `/output/<id>.out`
(or `$MAKEFUN_OUTPUT_DIR`).

License: MIT (see LICENSE).
