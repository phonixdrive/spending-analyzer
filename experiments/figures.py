"""Draws the result figures of the paper from experiments/results/results.json.

    python experiments/figures.py        writes PDF files to experiments/results/figures/
"""

import json
import statistics as st
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
OUT = HERE / "results/figures"
BLUE, RED, GRAY, INK, SOFT, LINE = "#2B6CB0", "#C2502A", "#D5D6D2", "#1F1D1A", "#5F5E59", "#E4E4E0"
WIDTH = 4.8     # text width of the paper in inches

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"], "font.size": 7.5, "pdf.fonttype": 42,
    "axes.edgecolor": LINE, "axes.linewidth": .8, "axes.labelcolor": SOFT, "text.color": INK, "xtick.color": SOFT, "ytick.color": INK,
    "xtick.major.size": 0, "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 7.5,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False, "legend.fontsize": 7, "axes.axisbelow": True})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", pad_inches=.02)
    plt.close(fig)


def real_cards(r):
    c = r["real_cards"]
    small = [x for x in c["LLM"] if x["model"] == "haiku"]
    large = [x for x in c["LLM"] if x["model"] == "opus"][0]
    mean = lambda k: st.mean(x[k] for x in small)
    rows = [("Keyword rules", c["keyword rules"]), ("Trained classifier", c["classifier"]),
            ("Small LLM", {k: mean(k) for k in ("right", "sure_wrong", "asked")}), ("Large LLM", large)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 1.75), gridspec_kw={"width_ratios": [1.12, 1], "wspace": .28})

    for y, (name, x) in enumerate(rows):
        left = 0
        for k, color, ink in (("right", BLUE, "white"), ("sure_wrong", RED, "white"), ("asked", GRAY, INK)):
            v = 100 * x[k] / 320
            a.barh(y, v, left=left, height=.56, color=color, edgecolor="white", linewidth=1.2)
            if v > 7.5 or k == "right":
                a.text(left + v / 2, y, f"{x[k]:.0f}", ha="center", va="center", color=ink, fontsize=7)
            else:
                a.text(left + v / 2, y - .42, f"{x[k]:.0f}", ha="center", va="center", color=INK, fontsize=6.5)
            left += v
    a.set_yticks(range(4), [n for n, _ in rows])
    a.set_ylim(3.5, -.95)
    a.set_xlim(0, 100)
    a.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    a.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=k) for k in (BLUE, RED, GRAY)]
    a.legend(handles, ["right", "sure but wrong", "asks the student"], ncol=3, loc="upper left", bbox_to_anchor=(-.36, 1.2), handlelength=.8,
             handletextpad=.4, columnspacing=.9)

    curve = [p for p in c["classifier"]["curve"] if p[0] >= .05]
    b.plot([100 * p[0] for p in curve], [100 * p[1] for p in curve], color="#8C8B85", lw=1.4)
    b.text(60, 41, "trained\nclassifier", color=SOFT, fontsize=7, ha="center", va="center")
    for xs, marker, size in ((small, "o", 26), ([large], "D", 24)):
        b.scatter([100 * (x["right"] + x["sure_wrong"]) / 320 for x in xs], [100 * x["sure_wrong"] / (x["right"] + x["sure_wrong"]) for x in xs],
                  marker=marker, s=size, color=INK, edgecolor="white", linewidth=.8, zorder=3)
    b.text(72, 10.2, "small LLM\n(3 runs)", fontsize=7, va="center")
    b.text(53, -2.1, "large LLM", fontsize=7, va="center", ha="center")
    b.set_xlim(0, 101)
    b.set_ylim(-5, 46)
    b.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    b.set_yticks([0, 20, 40], ["0%", "20%", "40%"])
    b.grid(axis="y", color=LINE, lw=.6)
    b.set_xlabel("answered without asking", labelpad=2)
    b.set_title("share of those answers that is wrong", fontweight="normal", color=SOFT, fontsize=7)
    b.tick_params(axis="y", colors=SOFT)
    save(fig, "real_cards")


DESIGNS = [("keyword rules", "Keyword rules"), ("past answers, no LLM", "Past answers, no LLM"), ("LLM alone", "LLM alone"),
           ("without the two-match rule", "Both, no two-match rule"), ("final system", "Final system")]


def per_month(r, design, key):
    """Average over the four new student months, after averaging the repeats of each month."""
    g = defaultdict(list)
    for x in r["months"]:
        if x["design"] == design and not x["old_month"]:
            g[x["student"], x["month"]].append(x[key])
    assert len(g) == 4
    return st.mean(st.mean(v) for v in g.values())


def months(r):
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 1.3), sharey=True, gridspec_kw={"wspace": .22})
    for ax, (key, title, form) in zip(axes, [("asked", "questions", "{:.1f}"), ("sure_wrong", "sure but wrong", "{:.1f}"),
                                             ("wrong_dollars", "dollars in the wrong\ncategory", "${:,.0f}")]):
        v = [per_month(r, d, key) for d, _ in DESIGNS]
        ax.barh(range(len(v)), v, height=.56, color=["#B9BAB5"] * (len(v) - 1) + [BLUE])
        for y, x in enumerate(v):
            ax.text(x + max(v) * .03, y, form.format(x), va="center", fontsize=7, fontweight="bold" if y == len(v) - 1 else "normal")
        ax.set_xlim(0, max(v) * 1.24)
        ax.set_ylim(len(v) - .5, -.5)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.set_title(title, fontweight="normal", color=SOFT, fontsize=7)
    axes[0].set_yticks(range(len(DESIGNS)), [n for _, n in DESIGNS])
    save(fig, "months")


def small_charges(r):
    s = r["small_charges"]
    fig, ax = plt.subplots(figsize=(2.35, 1.45))
    x, y = [p["asked"] for p in s[:-1]], [p["wrong_dollars"] + p["more_wrong_dollars"] for p in s[:-1]]
    ax.plot(x, y, color="#8C8B85", lw=1.4, zorder=2)
    ax.scatter(x[1:], y[1:], s=22, color="#8C8B85", edgecolor="white", linewidth=.8, zorder=3)
    ax.scatter(x[:1], y[:1], s=30, color=BLUE, edgecolor="white", linewidth=.8, zorder=4)
    for p, a, b in zip(s, x, y):
        if p["limit"] in (10, 20, 50):
            ax.annotate(f"guess under ${p['limit']}", (a, b), xytext=(5, 4), textcoords="offset points", fontsize=6.8)
    ax.annotate("always ask\n(final system)", (x[0], y[0]), xytext=(4, 3), textcoords="offset points", fontsize=6.8, va="bottom")
    ax.set_xlim(0, 21)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 50, 100], ["$0", "$50", "$100"])
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.grid(axis="y", color=LINE, lw=.6)
    ax.tick_params(axis="y", colors=SOFT)
    ax.set_xlabel("questions per month", labelpad=2)
    ax.set_title("dollars in the wrong category", fontweight="normal", color=SOFT, fontsize=7)
    save(fig, "small_charges")


def privacy(r):
    p = r["code_only"]["privacy"]["set 2"]
    rows = [("nothing removed (A2)", "A2, no filter"), ("A3 filter", "A3 filter"), ("first A4 filter", "First A4 filter"), ("final system", "Final system")]
    fig, ax = plt.subplots(figsize=(1.5, 1.36))
    for y, (key, _) in enumerate(rows):
        names = p[key]["names_still_sent"]
        rest = p[key]["still_sent"] - names
        ax.barh(y, names, height=.56, color=RED, edgecolor="white", linewidth=1)
        ax.barh(y, rest, left=names, height=.56, color=BLUE, edgecolor="white", linewidth=1)
        ax.text(names + rest + 2, y, f"{names + rest}", va="center", fontsize=7, fontweight="bold" if key == "final system" else "normal")
    ax.set_yticks(range(len(rows)), [n for _, n in rows])
    ax.set_ylim(len(rows) - .5, -.5)
    ax.set_xlim(0, 112)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=k) for k in (RED, BLUE)], ["names", "numbers and codes"], ncol=2, loc="upper left",
              bbox_to_anchor=(-.68, 1.24), handlelength=.8, handletextpad=.4, columnspacing=.9)
    save(fig, "privacy")


def main():
    r = json.loads((HERE / "results/results.json").read_text(encoding="utf-8"))
    for draw in (real_cards, months, small_charges, privacy):
        draw(r)
    print("figures are in", OUT)


if __name__ == "__main__":
    main()
