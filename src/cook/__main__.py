"""Compare the four ways to choose the cooking time and write reports/, assets/ and web/data.json."""
import json
from pathlib import Path

import matplotlib
import yaml

from .model import RULES, compare

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
C = yaml.safe_load((ROOT / "config.yml").read_text())


def main():
    base = compare(C)
    vary = {v: compare({**C, "variation": v}) for v in (0.5, 0.75, 1.0, 1.25, 1.5)}
    when = {a: compare({**C, "sample_at": a})["sample"] for a in (20, 30, 40, 50, 60, 70, 80, 90)}
    lab = {e: compare({**C, "sample_error": e})["sample"] for e in (0.05, 0.1, 0.15)}
    (ROOT / "reports/results.json").write_text(json.dumps({"base": base, "by_variation": vary, "by_sample_minute": when, "by_sample_error": lab}, indent=1))
    (ROOT / "web/data.json").write_text(json.dumps(C))
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    ax.plot(list(when), [v["good"] for v in when.values()], color="#2f5d3a", lw=2.6, marker="o", ms=4)
    ax.axhline(base["test"]["good"], color="#a8641c", lw=2, ls="--")
    ax.text(90, base["test"]["good"] - 2, "Quick test only, no sample", color="#8a5012", ha="right", va="top")
    ax.set(ylim=(0, 100), xlabel="Minute of the cook at which the sample is taken", ylabel="Loads in grade, %")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "assets/sample.png")
    for t, x in (("base", base), *vary.items()):
        print(t, {k: {a: round(b, 1) for a, b in x[k].items()} for k in RULES})
    print({k: round(v["good"], 1) for k, v in when.items()}, {k: round(v["good"], 1) for k, v in lab.items()})


if __name__ == "__main__":
    main()
