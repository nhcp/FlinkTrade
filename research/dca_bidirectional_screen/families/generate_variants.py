"""
Deterministic stratified sampler used once to pick the 20 pre-registered
variants per family in ../variants.py from each family module's PARAM_GRID.

Not part of the walk-forward run path -- this is the generator that produced
variants.py's literal contents. Re-running it regenerates the same picks
(pure function of each PARAM_GRID, no randomness) and is here so the
selection method is inspectable/reproducible, mirroring
research/families/generate_gates.py's role for the general family sweep.
"""
import importlib.util
import itertools
from pathlib import Path

FAMILIES_DIR = Path(__file__).resolve().parent
FAMILIES = ["trend_regime", "atr_volatility", "momentum_exhaustion", "volume_orderflow", "ml_classifier"]
N_PER_FAMILY = 20


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, FAMILIES_DIR / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stratified_picks(grid: dict, n: int) -> list:
    """Evenly-spaced stride sample over the sorted cartesian product of grid -- deterministic, no fitting."""
    keys = sorted(grid.keys())
    combos = [dict(zip(keys, c)) for c in itertools.product(*[grid[k] for k in keys])]
    total = len(combos)
    if total <= n:
        return combos
    stride = total / n
    idxs = sorted(set(int(i * stride) for i in range(n)))
    i = 0
    while len(idxs) < n:
        cand = idxs[-1] + 1 + i
        if cand < total and cand not in idxs:
            idxs.append(cand)
            idxs = sorted(set(idxs))
        i += 1
    return [combos[i] for i in idxs[:n]]


if __name__ == "__main__":
    for fam in FAMILIES:
        mod = _load(fam)
        picks = stratified_picks(mod.PARAM_GRID, N_PER_FAMILY)
        print(f"{fam}: grid={len(list(itertools.product(*mod.PARAM_GRID.values())))} picked={len(picks)}")
