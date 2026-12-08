#!/usr/bin/env python3
"""0/1 Knapsack Blitz: exact solver, fastest-CPU-time entry.

Method: Pareto-frontier DP ("best-pairs" list), one method for every case.

The state is the set of non-dominated (weight, value) pairs: a pair is kept
only when no lighter pair reaches at least its value.  The list is built
item by item; merging the shifted list into the frontier drops every
dominated pair, so the frontier stays tiny on most cases (it is bounded by
min(W, total value) distinct values).

Two representations of the same state, switched by density (never by the
clock, never by a pre-chosen case kind):
  * sparse: two parallel sorted lists (weights, values), merged per item;
  * dense: the prefix-max array A[w] = best value with weight <= w, whose
    record highs ARE the frontier.  The update
    A_new[w] = max(A[w], A[w-wi] + vi) is exactly the frontier update
    written on the dense envelope, so switching representation changes
    nothing about the answer.  Dense wins when the frontier is large
    relative to W (small W, many items); sparse wins when W is huge.

Safety nets (deterministic, budgeted by work, never by the clock):
  * FRONTIER_CAP: if the frontier ever exceeds this many pairs, the case
    is re-solved from scratch by a fallback chosen on the four bounds the
    rules guarantee (capacity DP, value DP, or meet-in-the-middle).
  * WORK_BUDGET: cumulative merge work is counted; past the budget the
    case falls back the same way, so no adversarial instance can make the
    frontier loop run away.
  * all-fit fast path: when every usable item fits, the answer is the sum.

Contract: reads the single batch file from /input/<id>.in, writes one
answer line per case to /output/<id>.out.  Standard input is closed and
standard output is not read, so this program never touches either.
Standard library only.  Fully deterministic: no clock, no randomness, no
dict-order dependence; two runs write byte-identical output.
"""

import os
from bisect import bisect_right
from itertools import accumulate

INPUT_DIR = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
OUTPUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

FRONTIER_CAP = 8192      # pairs; past this, fall back to array DP / MITM
WORK_BUDGET = 3000000    # counted merge steps; past this, fall back
DENSE_MIN = 48           # frontier pairs before the dense switch is considered
DENSE_W_MAX = 8192       # dense array only for capacities up to this


def dense_run(A, items, W):
    """Pareto update on the dense prefix-max envelope A[0..W].

    A[w] = best value with total weight <= w.  The update is the frontier
    update: a subset either skips the item (value A[w]) or takes it
    (value A[w-wi] + vi, from the old envelope).  Slices are read from the
    old list; the comprehension builds the new tail before assignment.
    """
    for wi, vi in items:
        if wi > W or vi == 0:
            continue
        A[wi:] = [a if a >= b else b
                  for a, b in zip(A[wi:], [x + vi for x in A[:W + 1 - wi]])]
    return A[W]


def capacity_dp(items, W):
    """Exact DP over capacities, via the dense Pareto envelope."""
    return dense_run([0] * (W + 1), items, W)


def value_dp(items, W, total_v):
    """Exact DP over values: dp[v] = min weight achieving value v.

    Only called when n * total_v <= 2,000,000, so the array stays small.
    """
    INF = 1 << 62
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for wi, vi in items:
        if vi == 0:
            continue
        dp[vi:] = [a if a <= b else b
                   for a, b in zip(dp[vi:], [x + wi for x in dp[:total_v + 1 - vi]])]
    best = 0
    for v, w in enumerate(dp):
        if w <= W and v > best:
            best = v
    return best


def mitm(items, W):
    """Exact meet-in-the-middle for n <= 30.

    Right half enumerated, sorted by weight, reduced to record highs;
    each left subset is completed with a binary search (bisect, C speed).
    """
    n = len(items)
    half = n // 2
    right = items[half:]
    subs = [(0, 0)]
    for wi, vi in right:
        subs += [(w + wi, v + vi) for w, v in subs if w + wi <= W]
    subs.sort()
    rw = []
    rv = []
    best = -1
    for w, v in subs:
        if v > best:
            rw.append(w)
            rv.append(v)
            best = v
    left = items[:half]
    subs2 = [(0, 0)]
    for wi, vi in left:
        subs2 += [(w + wi, v + vi) for w, v in subs2 if w + wi <= W]
    ans = 0
    for w, v in subs2:
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def fallback(items, W, total_v, depth=0):
    """Deterministic fallback, chosen on the four bounds the rules guarantee.

    Every case meets at least one of: n*W <= 2,000,000 (capacity DP),
    n*total_value <= 2,000,000 (value DP), n <= 30 (meet-in-the-middle),
    or all items fit (handled before this is called).  The depth-0 retry
    below only exists for instances outside that guarantee: it gives the
    frontier one more chance with a much larger cap, and the depth-1
    branch is a best-effort array DP with no further recursion.
    """
    n = len(items)
    if n * W <= 2000000:
        return capacity_dp(items, W)
    if n * total_v <= 2000000:
        return value_dp(items, W, total_v)
    if n <= 30:
        return mitm(items, W)
    if depth == 0:
        return frontier_solve(items, W, total_v, cap=FRONTIER_CAP * 16,
                              budget=WORK_BUDGET * 2, depth=1)
    if n * W <= n * total_v:
        return capacity_dp(items, W)
    return value_dp(items, W, total_v)


def frontier_solve(items, W, total_v, cap=FRONTIER_CAP, budget=WORK_BUDGET, depth=0):
    """Pareto-frontier DP with a dense switch and a capped fallback."""
    fw = [0]
    fv = [0]
    work = 0
    n = len(items)
    for pos in range(n):
        wi, vi = items[pos]
        k = bisect_right(fw, W - wi)
        if k == 0:
            continue
        nw = []
        nv = []
        m = len(fw)
        i = 0
        j = 0
        best = -1
        while i < m or j < k:
            if j >= k:
                w = fw[i]
                v = fv[i]
                i += 1
            elif i >= m:
                w = fw[j] + wi
                v = fv[j] + vi
                j += 1
            else:
                a = fw[i]
                b = fw[j] + wi
                if a < b:
                    w = a
                    v = fv[i]
                    i += 1
                elif a > b:
                    w = b
                    v = fv[j] + vi
                    j += 1
                else:
                    # Equal weight: take the larger value first, so the
                    # smaller one is dropped as dominated and no weight
                    # ever appears twice in the frontier.
                    if fv[i] >= fv[j] + vi:
                        w = a
                        v = fv[i]
                        i += 1
                    else:
                        w = b
                        v = fv[j] + vi
                        j += 1
            if v > best:
                nw.append(w)
                nv.append(v)
                best = v
        fw = nw
        fv = nv
        work += m + k
        if len(fw) > cap or work > budget:
            return fallback(items, W, total_v, depth)
        if len(fw) >= DENSE_MIN and W <= (len(fw) << 2) and W <= DENSE_W_MAX:
            # Dense switch: the prefix-max envelope of the frontier.
            A = [0] * (W + 1)
            for wgt, val in zip(fw, fv):
                A[wgt] = val
            A = list(accumulate(A, max))
            return dense_run(A, items[pos + 1:], W)
    return fv[-1]


def solve_case(items, W):
    """One case.  items is the raw list of (weight, value) pairs."""
    usable = []
    total_w = 0
    total_v = 0
    for w, v in items:
        if w <= W and v > 0:
            usable.append((w, v))
            total_w += w
            total_v += v
    if not usable:
        return 0
    if total_w <= W:
        return total_v
    return frontier_solve(usable, W, total_v)


def main():
    names = [f for f in os.listdir(INPUT_DIR) if f.endswith(".in")]
    names.sort()
    name = names[0]
    with open(os.path.join(INPUT_DIR, name), "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    p = 0
    t = nums[p]
    p += 1
    out = []
    for _ in range(t):
        n = nums[p]
        W = nums[p + 1]
        p += 2
        items = []
        for _ in range(n):
            items.append((nums[p], nums[p + 1]))
            p += 2
        out.append(str(solve_case(items, W)))
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, name[:-3] + ".out"), "wb") as fh:
        fh.write(("\n".join(out) + "\n").encode())


if __name__ == "__main__":
    main()
