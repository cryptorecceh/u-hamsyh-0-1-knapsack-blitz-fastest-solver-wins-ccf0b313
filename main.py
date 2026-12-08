"""Fast exact 0/1 knapsack solver (pure Python standard library).

Reads a batch of knapsack instances from /input/<id>.in (the only file in
/input) and writes one maximum total value per case to /output/<id>.out.
(The local process driver names those directories through the
MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR environment variables instead;
both are honoured, with the literal paths as fallback.)
When /input holds no .in file it falls back to reading stdin and writing
stdout, which is only useful for local testing -- the grader always uses
the file pair.

Input format: first number T, then per case N and W followed by N pairs of
weight and value.  Output: one exact optimal integer per case, in order.

For every case at least one of four bounds holds (see the competition
rules), so a per-case method pick is always fast and exact:

  * every usable item fits            -> answer is the total value
  * n * W small                        -> DP over capacities
  * n * total value small              -> DP over values (min weight)
  * n <= 30                            -> meet in the middle

Usable means weight <= W; value-0 items can never help and are dropped.
The DP updates run as slice assignments built from list comprehensions
so the inner loop stays tight; the method with the smaller estimated
cell count wins.
"""

import os
from bisect import bisect_right

# Largest DP the rules ever ask for: n * W or n * total value <= 2,000,000.
LIMIT = 2_000_000


def dp_capacity(items, W):
    """Max value for each capacity 0..W.  dp[c] after an item is the best
    value using items so far with total weight exactly at most c."""
    dp = [0] * (W + 1)
    for w, v in items:
        # Candidates taking this item: shift dp left by w, add v.
        # Elementwise max against the old row, in a list comprehension.
        dp[w:] = [a if a >= b else b
                  for a, b in zip(dp[w:], [x + v for x in dp[:W + 1 - w]])]
    return dp[W]


def dp_values(items, W, total_value):
    """Min weight for each value 0..total_value; answer is the largest
    value whose min weight still fits in W."""
    INF = 1 << 62
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b else b
                  for a, b in zip(dp[v:], [x + w for x in dp[:total_value + 1 - v]])]
    for x in range(total_value, -1, -1):
        if dp[x] <= W:
            return x
    return 0


def _subset_sums(items):
    """All (weight, value) pairs of subsets, built by doubling."""
    out = [(0, 0)]
    for w, v in items:
        out += [(sw + w, sv + v) for sw, sv in out]
    return out


def meet_in_middle(items, W):
    """Split in two halves, enumerate both, keep the left half pruned to
    its Pareto frontier (sorted by weight, strictly rising value), then
    pair each right subset with the best left subset that still fits."""
    half = len(items) // 2
    left = _subset_sums(items[:half])
    right = _subset_sums(items[half:])
    left.sort()
    lw = []
    lv = []
    best = -1
    for w, v in left:
        if v > best:
            best = v
            lw.append(w)
            lv.append(v)
    ans = 0
    for w, v in right:
        if w > W:
            continue
        i = bisect_right(lw, W - w) - 1
        if i >= 0:
            t = v + lv[i]
            if t > ans:
                ans = t
    return ans


def sparse_pairs(items, W):
    """Fallback: keep the Pareto frontier of (weight, value) pairs, item
    by item.  Exact; only reached when no bound above applies, which the
    rules say cannot happen -- it is here so the solver never gives up."""
    frontier = [(0, 0)]
    for w, v in items:
        cand = [(fw + w, fv + v) for fw, fv in frontier if fw + w <= W]
        merged = sorted(frontier + cand)
        frontier = []
        best = -1
        for fw, fv in merged:
            if fv > best:
                best = fv
                frontier.append((fw, fv))
    return frontier[-1][1] if frontier else 0


def solve_case(items, W):
    """items: usable (weight <= W, value > 0) pairs.  Returns the optimum."""
    n = len(items)
    if n == 0 or W == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    c_cap = n * W
    c_val = n * total_v
    if c_cap <= LIMIT and c_cap <= c_val:
        return dp_capacity(items, W)
    if c_val <= LIMIT:
        return dp_values(items, W, total_v)
    if n <= 30:
        return meet_in_middle(items, W)
    if c_cap <= LIMIT:
        return dp_capacity(items, W)
    return sparse_pairs(items, W)


def solve_all(nums):
    """Walk the flat number list: T, then per case N, W, N pairs."""
    t = nums[0]
    i = 1
    out = []
    for _ in range(t):
        n, W = nums[i], nums[i + 1]
        i += 2
        items = []
        for _ in range(n):
            w, v = nums[i], nums[i + 1]
            i += 2
            if w <= W and v > 0:
                items.append((w, v))
        out.append(str(solve_case(items, W)))
    return "\n".join(out) + ("\n" if out else "")


def main():
    # The grader mounts the case at /input and collects /output; on the
    # local process driver those mounts are host directories named by
    # MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR instead, so read the env
    # vars with the literal paths as fallback -- the same on every driver.
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    data = None
    out_path = None
    try:
        names = os.listdir(in_dir)
    except OSError:
        names = []
    ins = [nm for nm in names if nm.endswith(".in")]
    if ins:
        name = ins[0]
        with open(in_dir + "/" + name, "rb") as f:
            data = f.read()
        out_path = out_dir + "/" + name[:-3] + ".out"
        os.makedirs(out_dir, exist_ok=True)
    if data is None:
        import sys
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    text = solve_all(nums) if nums else ""
    if out_path is None:
        import sys
        sys.stdout.write(text)
    else:
        with open(out_path, "w") as f:
            f.write(text)


if __name__ == "__main__":
    main()
