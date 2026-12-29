"""Exact 15-puzzle solver: A* with additive pattern databases.

Heuristic: disjoint additive PDBs for tile groups {1,2,3,4,8},
{5,6,7,9,10}, {11,12,13,14,15}; groups 1 and 3 are blank-aware,
group 2 is blankless. Tables store capped residuals over Manhattan
distance, 2 bits per entry, lzma+base64 in tables.txt. The same
tables are read a second time on the transposed board (the main
diagonal symmetry fixes the blank's goal corner, so distance is
preserved) and the heuristic is the max of the two readings.
A* expands by f=g+h with deeper-g tie-breaking and proves each
answer optimal before printing it.
"""
import base64
import heapq
import lzma
import os
import sys

GROUPS = ((1, 2, 3, 4, 8), (5, 6, 7, 9, 10), (11, 12, 13, 14, 15))
MODES = (1, 0, 1)  # blank-aware, blankless, blank-aware
SIZES = (4194304, 262144, 4194304)
GOAL = sum((i + 1) << (4 * i) for i in range(15))
NB = []
for _c in range(16):
    _r, _co = divmod(_c, 4)
    _n = []
    if _r > 0:
        _n.append(_c - 4)
    if _r < 3:
        _n.append(_c + 4)
    if _co > 0:
        _n.append(_c - 1)
    if _co < 3:
        _n.append(_c + 1)
    NB.append(tuple(_n))
SH = [4 * c for c in range(16)]


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "tables.txt"), "rb") as fh:
        raw = lzma.decompress(base64.b64decode(fh.read()))
    tabs = []
    off = 0
    for size in SIZES:
        tabs.append(raw[off:off + size])
        off += size
    return tabs


def build_solver(tabs):
    PI = [0] * 16
    PW = [0] * 16
    for pi, tiles in enumerate(GROUPS):
        for slot, t in enumerate(tiles):
            PI[t] = pi
            PW[t] = 1 << (4 * slot)
    bpw = [(1 << 20) if MODES[pi] else 0 for pi in range(3)]
    BD = [0] * 256
    BDT = [0] * 256
    TD = [0] * (16 * 256)
    TDT = [0] * (16 * 256)
    DM = [0] * (16 * 256)

    def tr(cell):
        r, c = divmod(cell, 4)
        return c * 4 + r

    def tau(t):
        if t == 0:
            return 0
        gr, gc = divmod(t - 1, 4)
        return gc * 4 + gr + 1

    for b in range(16):
        for c in range(16):
            BD[b * 16 + c] = ((c - b) * bpw[0]) + (((c - b) * bpw[1]) << 24) + (((c - b) * bpw[2]) << 48)
            BDT[b * 16 + c] = ((tr(c) - tr(b)) * bpw[0]) + (((tr(c) - tr(b)) * bpw[1]) << 24) + (((tr(c) - tr(b)) * bpw[2]) << 48)
    for t in range(1, 16):
        gr, gc = divmod(t - 1, 4)
        tt = tau(t)
        for b in range(16):
            for c in range(16):
                TD[t * 256 + b * 16 + c] = ((b - c) * PW[t]) << (24 * PI[t])
                TDT[t * 256 + b * 16 + c] = ((tr(b) - tr(c)) * PW[tt]) << (24 * PI[tt])
                DM[t * 256 + c * 16 + b] = (abs(b // 4 - gr) + abs(b % 4 - gc)) - (abs(c // 4 - gr) + abs(c % 4 - gc))
    T0, T1, T2 = tabs

    def resid(pk):
        i0 = pk & 0xFFFFFF
        i1 = (pk >> 24) & 0xFFFFFF
        i2 = pk >> 48
        return (((T0[i0 >> 2] >> ((i0 & 3) * 2)) & 3)
                + ((T1[i1 >> 2] >> ((i1 & 3) * 2)) & 3)
                + ((T2[i2 >> 2] >> ((i2 & 3) * 2)) & 3))

    def solve(board):
        pos = [0] * 16
        state = 0
        man = 0
        for cell, t in enumerate(board):
            pos[t] = cell
            state |= t << SH[cell]
            if t:
                man += abs(cell // 4 - (t - 1) // 4) + abs(cell % 4 - (t - 1) % 4)
        blank = pos[0]
        pk = 0
        for pi, tiles in enumerate(GROUPS):
            s = 0
            for slot, t in enumerate(tiles):
                s |= pos[t] << (4 * slot)
            if MODES[pi]:
                s |= blank << 20
            pk |= s << (24 * pi)
        posT = [0] * 16
        for cell, t in enumerate(board):
            posT[tau(t)] = tr(cell)
        pkT = 0
        for pi, tiles in enumerate(GROUPS):
            s = 0
            for slot, t in enumerate(tiles):
                s |= posT[t] << (4 * slot)
            if MODES[pi]:
                s |= posT[0] << 20
            pkT |= s << (24 * pi)
        r1 = resid(pk)
        r2 = resid(pkT)
        h = man + 2 * (r1 if r1 > r2 else r2)
        # node int: man6 | pk72 | pkT72 | blank4 | state64 | (127-g)7 | f7
        heap = [(h << 225) | (127 << 218) | (state << 154) | (blank << 150) | (pkT << 78) | (pk << 6) | man]
        seen = {state: 0}
        seen_get = seen.get
        TDl, DMl, TDTl, BDl, BDTl, NBl, SHl = TD, DM, TDT, BD, BDT, NB, SH
        push = heapq.heappush
        pop = heapq.heappop
        while heap:
            node = pop(heap)
            man = node & 63
            pk = (node >> 6) & 0xFFFFFFFFFFFFFFFFFF
            pkT = (node >> 78) & 0xFFFFFFFFFFFFFFFFFF
            b = (node >> 150) & 15
            st = (node >> 154) & 0xFFFFFFFFFFFFFFFF
            g = 127 - ((node >> 218) & 127)
            if seen_get(st, -1) < g:
                continue
            if st == GOAL:
                return g
            ng = g + 1
            sb = SHl[b]
            for c in NBl[b]:
                sc = SHl[c]
                t = (st >> sc) & 15
                ns = st ^ (t << sc) ^ (t << sb)
                if seen_get(ns, 999) <= ng:
                    continue
                seen[ns] = ng
                npk = pk + BDl[b * 16 + c] + TDl[t * 256 + b * 16 + c]
                npkT = pkT + BDTl[b * 16 + c] + TDTl[t * 256 + b * 16 + c]
                nman = man + DMl[t * 256 + c * 16 + b]
                i0 = npk & 0xFFFFFF; i1 = (npk >> 24) & 0xFFFFFF; i2 = npk >> 48
                j0 = npkT & 0xFFFFFF; j1 = (npkT >> 24) & 0xFFFFFF; j2 = npkT >> 48
                r1 = ((T0[i0 >> 2] >> ((i0 & 3) * 2)) & 3) + ((T1[i1 >> 2] >> ((i1 & 3) * 2)) & 3) + ((T2[i2 >> 2] >> ((i2 & 3) * 2)) & 3)
                r2 = ((T0[j0 >> 2] >> ((j0 & 3) * 2)) & 3) + ((T1[j1 >> 2] >> ((j1 & 3) * 2)) & 3) + ((T2[j2 >> 2] >> ((j2 & 3) * 2)) & 3)
                f = ng + nman + 2 * (r1 if r1 > r2 else r2)
                push(heap, (f << 225) | ((127 - ng) << 218) | (ns << 154) | (c << 150) | (npkT << 78) | (npk << 6) | nman)
        return -1

    return solve


def solve_easy(board, cap=80000):
    """A* on Manhattan distance only; None if expansion cap exceeded."""
    pos = [0] * 16
    state = 0
    man = 0
    for cell, t in enumerate(board):
        pos[t] = cell
        state |= t << SH[cell]
        if t:
            man += abs(cell // 4 - (t - 1) // 4) + abs(cell % 4 - (t - 1) % 4)
    heap = [(man, 0, state, pos[0], man)]
    seen = {state: 0}
    exp = 0
    while heap:
        f, negg, st, b, man = heapq.heappop(heap)
        g = -negg
        if seen.get(st, -1) < g:
            continue
        if st == GOAL:
            return g
        exp += 1
        if exp > cap:
            return None
        ng = g + 1
        for c in NB[b]:
            t = (st >> SH[c]) & 15
            ns = st ^ (t << SH[c]) ^ (t << SH[b])
            if seen.get(ns, 999) <= ng:
                continue
            seen[ns] = ng
            dm = (abs(b // 4 - (t - 1) // 4) + abs(b % 4 - (t - 1) % 4)) - (abs(c // 4 - (t - 1) // 4) + abs(c % 4 - (t - 1) % 4))
            heapq.heappush(heap, (ng + man + dm, -ng, ns, c, man + dm))
    return None


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    if not names:
        names = os.listdir(in_dir)
    name = sorted(names)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    boards = [nums[i:i + 16] for i in range(0, len(nums) - 15, 16)]
    answers = None
    if all(sum(abs(cell // 4 - (t - 1) // 4) + abs(cell % 4 - (t - 1) % 4)
               for cell, t in enumerate(bd) if t) <= 28 for bd in boards):
        trial = [solve_easy(bd) for bd in boards]
        if all(a is not None for a in trial):
            answers = [str(a) for a in trial]
    if answers is None:
        solve = build_solver(load_tables())
        answers = [str(solve(bd)) for bd in boards]
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
