# 0/1 Knapsack Blitz: Fastest Solver Wins

[![Competition](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/dewikagura/0-1-knapsack-blitz-fastest-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/dewikagura/0-1-knapsack-blitz-fastest-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Entry for the [0/1 Knapsack Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) bounty on [make.fun](https://make.fun).

## The method: Pareto-frontier DP, one method for every case

`main.py` keeps the set of non-dominated (weight, value) pairs — the
Pareto frontier — built item by item. A pair survives only when no
lighter pair reaches at least its value, so the frontier stays tiny on
most cases: it is bounded by min(W, total value) distinct values (61
pairs on the N=20,000, W=60 test; a few hundred on the N=80–120,
W=500–800 tests). This is the same method the graders' own second
verifier used to cross-check every hidden answer.

Two representations of the same state, switched by density (never by
the clock, never by a pre-chosen case kind):

- **Sparse:** two parallel sorted lists (weights, values), merged per
  item. Wins when W is huge.
- **Dense:** the prefix-max array `A[w]` = best value with weight ≤ w,
  whose record highs *are* the frontier. The update
  `A_new[w] = max(A[w], A[w-wi] + vi)` is exactly the frontier update
  written on the dense envelope, so switching representation changes
  nothing about the answer. Dense wins when the frontier is large
  relative to W, and its hot loop runs as list comprehensions (C speed).

Safety nets, all deterministic and budgeted by work, never by the clock:

- **Frontier cap (8,192 pairs) + work budget (3,000,000 counted merge
  steps):** if either trips, the case is re-solved from scratch by a
  fallback chosen on the four bounds the rules guarantee — capacity DP,
  value DP, or meet-in-the-middle. The correlated meet-in-the-middle
  cases (values ≈ weight/1,000) are exactly where the frontier doubles
  per item; the cap catches them and MITM answers them in ~0.1 s.
- **All-fit fast path:** when every usable item fits, the answer is
  their total value.

## The contract

- Reads the single batch file from `/input/<id>.in`, writes one answer
  line per case to `/output/<id>.out`. Standard input is closed and
  standard output is not read — this program never touches either.
- Python 3.13, standard library only, no network.
- Fully deterministic: no clock, no randomness, no dict-order
  dependence. Two runs write byte-identical output (verified).

## How to run

```sh
python3 main.py
```

With `/input/<id>.in` present, answers land in `/output/<id>.out`.
For local testing, `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` stand
in for `/input` / `/output`.

## Verification

- All 4 public dev examples pass exactly (`ex1-brief`, `ex2-brief`,
  `ex3-edges`, `p1-practice`).
- Differential-tested against an independent reference solver (brute
  force for n ≤ 20, textbook loops otherwise) on ~600 random cases
  across every bound kind, plus all of the graders' named traps
  (greedy-by-ratio, fractional knapsack, taking an item twice,
  `weight < room` vs `≤`, N=0, W=0, value-0 items, exact fits): 0
  mismatches.
- Stress-tested on instances built like each of the 10 hidden tests,
  end to end including Python start-up and parsing: slowest was the
  N=20,000, W=60 case at 0.15 s local (cap 1.6 s) and the N=500,
  values-1–4 case at 0.21 s local (cap 1.6 s); every other shape ran
  in under 0.1 s local. The grader runs Python ~4–5× slower than a
  fast laptop, so the margin is roughly 2–4× on the tightest shapes.
- Adversarial cases verified: a value-dense instance with no bound
  applying (n=100) solves in 0.13 s; a perfectly correlated n=150
  instance (value = weight/1,000, no bound applying) matches an
  independent value-DP computation exactly.

## License

MIT — see [LICENSE](LICENSE).
