"""Draws the figures of the parameter reference into images/parameters.

Every curve is invented here with fixed numbers; no measured data are used. The formulas are the ones printed on the
pages, so the numbers in the figures follow from them. Run it from any folder: python parameters/make_figures.py
"""
import math
import pathlib

import matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent.parent / "images" / "parameters"
# Mid tones on a transparent background: readable on white and on dark paper.
INK, BLUE, ORANGE, GREEN = "#767676", "#2f7fd6", "#d9641f", "#1a9a72"
plt.rcParams.update({
    "svg.fonttype": "none", "svg.hashsalt": "msdial", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "lines.linewidth": 2, "lines.solid_capstyle": "round",
    "legend.frameon": False, "axes.titlesize": 10, "axes.titlecolor": INK, "axes.titlelocation": "left",
})


# ---- the formulas -------------------------------------------------------------------------------------------------
def linear_weighted(x, level):
    """y_i = sum_j (L + 1 - |j|) / (L + 1)^2 * x_(i+j); a point outside the trace counts as x_i."""
    n = len(x)
    y = np.zeros(n)
    for i in range(n):
        for j in range(-level, level + 1):
            y[i] += (level + 1 - abs(j)) / (level + 1) ** 2 * (x[i + j] if 0 <= i + j < n else x[i])
    return y


def gaussian_similarity(difference, tolerance):
    return np.exp(-0.5 * (np.asarray(difference) / tolerance) ** 2)


def _bins(measured, library, width):
    """Pairs of summed intensities at every m/z that one of the two spectra shows (the ions here lie far apart)."""
    centres = []
    for mz in sorted([m for m, _ in measured] + [m for m, _ in library]):
        if not centres or mz >= centres[-1] + width:
            centres.append(mz)
    total = lambda spectrum, c: sum(i for m, i in spectrum if c - width <= m < c + width)
    rows = np.array([(c, total(measured, c), total(library, c)) for c in centres], float)
    rows[:, 1] /= rows[:, 1].max()
    rows[:, 2] /= rows[:, 2].max()
    return rows


def simple_dot_product(measured, library, width=0.025):
    _, m, r = _bins(measured, library, width).T
    return np.sqrt(m * r).sum() / math.sqrt(m.sum() * r.sum())


def _few_ions(r):
    return {1: 0.75, 2: 0.88, 3: 0.94, 4: 0.97}.get(int((r > 0.1).sum()), 1.0)


def weighted_dot_product(measured, library, width=0.025):
    mz, m, r = _bins(measured, library, width).T
    k = m >= 0.01
    return math.sqrt(np.sqrt(m * r)[k].dot(mz[k]) ** 2 / (m[k].dot(mz[k]) * r[k].dot(mz[k])) * _few_ions(r))


def reverse_dot_product(measured, library, width=0.025):
    rows = _bins(measured, library, width)
    mz, m, r = rows[rows[:, 2] > 0].T
    m = m / m.max()
    k = r >= 0.01
    return math.sqrt(np.sqrt(m * r)[k].dot(mz[k]) ** 2 / (m[k].dot(mz[k]) * r[k].dot(mz[k])) * _few_ions(r))


# ---- helpers ------------------------------------------------------------------------------------------------------
def gauss(t, centre, sigma, height):
    return height * np.exp(-0.5 * ((t - centre) / sigma) ** 2)


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg", transparent=True, bbox_inches="tight", metadata={"Date": None, "Creator": None})
    plt.close(fig)


def span(ax, x, y0, y1, text, colour=INK, side=1):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", color=colour, lw=1.2, shrinkA=0, shrinkB=0))
    ax.text(x + side * 0.6, (y0 + y1) / 2, text, ha="left" if side > 0 else "right", va="center")


def bare(ax, x="Scan", y="Intensity"):
    ax.set(xlabel=x, ylabel=y, yticks=[])
    ax.tick_params(length=0)


# ---- the figures --------------------------------------------------------------------------------------------------
def peak_height():
    t = np.arange(0, 61)
    noise = np.random.default_rng(3).normal(0, 60, len(t))
    raw = 700 + 9 * t + gauss(t, 27, 4.2, 3000) + noise
    y = linear_weighted(raw, 3)
    left, right, top = 15, 40, int(y.argmax())
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(t, raw, ".", color=INK, ms=4, label="measured")
    ax.plot(t, y, color=BLUE, label="smoothed")
    ax.plot([left, right], [y[left], y[right]], "o", color=ORANGE, ms=8)
    for x, name in ((left, "left edge"), (right, "right edge")):
        ax.text(x, y[x] + (260 if x == right else 330), name, ha="left" if x == right else "right")
    ax.hlines(y[right], top, right, color=INK, lw=0.8, ls=":")
    span(ax, top, y[right], y[top], "")
    ax.text(top + 6.5, 0.62 * y[top], "height above the higher edge:\ncompared with the minimum peak height", va="center")
    ax.annotate("", (left, 520), (right, 520), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2))
    ax.text((left + right) / 2, 400, "scans between the edges: compared with the minimum peak width", ha="center", va="top")
    ax.set_ylim(0, 4300)
    ax.legend(loc="upper right")
    bare(ax)
    save(fig, "peak-height")


def smoothing():
    t = np.arange(0, 70)
    raw = 200 + gauss(t, 20, 1.5, 3000) + gauss(t, 47, 5, 3000) + np.random.default_rng(5).normal(0, 170, len(t))
    fig, axes = plt.subplots(1, 3, figsize=(8, 2.5), sharey=True)
    for ax, level in zip(axes, (1, 3, 8)):
        ax.plot(t, raw, color=INK, lw=0.9, alpha=0.7)
        ax.plot(t, linear_weighted(raw, level), color=BLUE)
        ax.set_title(f"level {level}" + (": the narrow peak is cut down" if level == 8 else ""), fontsize=9.5)
        bare(ax, y="Intensity" if level == 1 else "")
    fig.tight_layout()
    save(fig, "smoothing")


def mass_slices():
    fig, ax = plt.subplots(figsize=(7, 2.3))
    for k in range(6):
        c = 300 + 0.1 * k
        ax.add_patch(plt.Rectangle((c - 0.1, k * 0.9), 0.2, 0.62, color=BLUE, alpha=0.28, lw=0))
        ax.plot([c, c], [k * 0.9, k * 0.9 + 0.62], color=BLUE, lw=1.5)
    ax.plot([300.23], [-0.75], "o", color=ORANGE, ms=8)
    ax.text(300.25, -0.75, "an ion at m/z 300.23 falls into two slices; its peak is kept once", va="center")
    ax.text(299.88, 5.0, "each bar: one chromatogram,\ncentre ± the slice width", ha="left", va="center")
    ax.set(xlim=(299.86, 300.72), ylim=(-1.3, 5.4), yticks=[], xlabel="m/z (mass slice width 0.1)")
    ax.spines["left"].set_visible(False)
    ax.ticklabel_format(useOffset=False)
    save(fig, "mass-slices")


def tail_spike():
    t = np.arange(0, 100.0)
    tail = np.where(t < 20, gauss(t, 20, 4, 1000), 1000 * np.exp(-(t - 20) / 19.0) + 25)
    y = tail + gauss(t, 57, 1.7, 75) + 40
    s, v = 57, 53
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(t, y, color=BLUE)
    b = y[95]
    ax.hlines(b, 5, 95, color=INK, lw=0.8, ls=":")
    ax.text(74, b - 18, "baseline b", va="top")
    span(ax, 20, b, y[20], "")
    ax.text(21.3, 0.25 * y[20], "H", weight="bold")
    span(ax, s, b, y[s], "")
    ax.text(s + 1.2, b + 50, "h", weight="bold")
    half = b + (y[20] - b) / 2
    x = np.where(y >= half)[0]
    ax.annotate("", (x[0], half), (x[-1], half), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2))
    ax.text(x[-1] + 3, half + 90, "W, width at half height", va="center")
    ax.annotate("", (20, 1075), (s, 1075), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2))
    ax.text((20 + s) / 2, 1090, "distance d", ha="center", va="bottom")
    ax.plot([s, v], [y[s], y[v]], "o", color=ORANGE, ms=7)
    ax.annotate("spike: prominence p = its top\nminus the lowest point before it", (s, y[s]), (63, 330), arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.set_ylim(-70, 1200)
    bare(ax)
    save(fig, "tail-spike")


def ladder():
    t = np.arange(0, 240)
    rng = np.random.default_rng(11)
    y = np.full(len(t), 900.0)
    for c in range(8, 236, 11):
        y += gauss(t, c + rng.normal(0, 1.8), 2.2, 190 * rng.uniform(0.75, 1.25))
    y += gauss(t, 150, 4, 1900)
    y = linear_weighted(y + rng.normal(0, 25, len(t)), 2)
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.plot(t, y, color=BLUE, lw=1.6)
    ax.annotate("kept: it stands out of the ripples", (153, 2600), (166, 2650), va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.annotate("ripples: small rises, all about alike", (74, 1130), (20, 1650), arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.set_ylim(0, 3000)
    bare(ax, "MS1 scan")
    save(fig, "ladder-noise")


def gaussian():
    d = np.linspace(-2.2, 2.2, 221)
    fig, ax = plt.subplots(figsize=(5.4, 2.7))
    ax.plot(d, gaussian_similarity(d, 1), color=BLUE)
    for x in (0, 1, 2):
        v = float(gaussian_similarity(x, 1))
        ax.plot([x], [v], "o", color=ORANGE, ms=8)
        ax.text(x + 0.09, v + 0.03, f"{v:.2f}")
    ax.axvspan(-1, 1, color=BLUE, alpha=0.12, lw=0)
    ax.text(-0.95, 0.06, "within the tolerance")
    ax.set(xlabel="difference divided by the tolerance", ylabel="similarity", ylim=(0, 1.15))
    save(fig, "gaussian-similarity")


def alignment_window():
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    rt, mz = np.meshgrid(np.linspace(4.84, 5.2, 121), np.linspace(249.98, 250.022, 121))
    score = 0.5 * gaussian_similarity(rt - 5.0, 0.1) + 0.5 * gaussian_similarity(mz - 250.0, 0.015)
    lines = ax.contour(rt, mz, score, [0.8, 0.9], colors=INK, linewidths=0.8)
    ax.clabel(lines, fmt="%.1f", fontsize=8)
    ax.add_patch(plt.Rectangle((4.9, 249.985), 0.2, 0.03, fill=False, ec=BLUE, lw=2))
    ax.plot([5.0], [250.0], "s", color=BLUE, ms=9)
    ax.text(5.006, 249.9985, "row (master)", va="top")
    ax.plot([4.965], [250.004], "o", color=GREEN, ms=9)
    ax.text(4.973, 250.004, "joins", va="center")
    ax.plot([5.135], [249.999], "X", color=ORANGE, ms=9)
    ax.text(5.142, 249.999, "too late:\nstarts its\nown row", va="center")
    ax.set(xlabel="Retention time (min)", ylabel="m/z", xlim=(4.84, 5.2), ylim=(249.98, 250.02),
           title="RT tolerance 0.1 min, MS1 tolerance 0.015; the lines show the score")
    ax.ticklabel_format(useOffset=False)
    save(fig, "alignment-window")


def gap_filling():
    t = np.linspace(4.7, 5.3, 61)
    rng = np.random.default_rng(8)
    traces = [("peak detected", gauss(t, 5.0, 0.035, 1000)), ("small peak: filled from the\nnearest local maximum", gauss(t, 5.03, 0.035, 230)),
              ("no maximum: filled only\n“by compulsion”", 60 + 260 * np.exp(-(t - 4.7) / 0.45))]
    fig, axes = plt.subplots(1, 3, figsize=(8, 2.5), sharey=True)
    for k, (ax, (title, y)) in enumerate(zip(axes, traces)):
        y = y + 40 + rng.normal(0, 7 if k < 2 else 0, len(t))
        ax.axvspan(4.9, 5.1, color=BLUE, alpha=0.12, lw=0)
        ax.plot(t, y, color=BLUE)
        c = [5.0, 5.03, 5.0][k]
        w = [0.09, 0.08, 0.05][k]
        m = (t >= c - w) & (t <= c + w)
        ax.fill_between(t[m], np.interp(t[m], t[m][[0, -1]], y[m][[0, -1]]) if k < 2 else 0, y[m], color=ORANGE, alpha=0.45, lw=0)
        ax.set_title(title, fontsize=9.5)
        bare(ax, "RT (min)", "Intensity" if k == 0 else "")
        ax.set_xticks([4.8, 5.0, 5.2])
    axes[0].text(5.0, 1120, "window", ha="center", fontsize=9)
    axes[0].set_ylim(0, 1230)
    fig.tight_layout()
    save(fig, "gap-filling")


def rt_anchors():
    x = np.array([1.6, 3.9, 6.2, 8.1, 10.4])
    d = np.array([0.03, 0.06, 0.13, 0.15, 0.12])
    t = np.linspace(0, 12, 200)
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.plot(t, np.interp(t, x, d), color=BLUE, label="shift added to every RT of this file")
    ax.plot(x, d, "o", color=BLUE, ms=8, label="anchor, kept")
    ax.plot([7.2], [0.025], "X", color=ORANGE, ms=9, label="anchor, dropped as an outlier")
    ax.axhline(0, color=INK, lw=0.8)
    ax.text(0.05, 0.036, "constant before\nthe first anchor", va="bottom", fontsize=9)
    ax.text(12, 0.114, "constant after the last", ha="right", va="top", fontsize=9)
    ax.set(xlabel="Retention time in this file (min)", ylabel="Reference − file (min)", xlim=(0, 12), ylim=(-0.012, 0.2))
    ax.legend(loc="upper left", ncols=3, fontsize=9, columnspacing=1.2, handletextpad=0.4)
    save(fig, "rt-anchors")


LIBRARY = [(85.03, 30.0), (127.04, 100.0), (145.05, 60.0), (163.06, 25.0)]
CLEAN = [(85.031, 260.0), (127.041, 1000.0), (145.051, 520.0), (163.061, 300.0)]
MIXED = CLEAN + [(69.034, 400.0), (110.02, 700.0), (188.07, 900.0)]


def dot_products():
    fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
    for ax, spectrum, title in zip(axes, (CLEAN, MIXED), ("only the ions of the compound", "with foreign ions")):
        base = max(i for _, i in spectrum)
        own = [(m, i) for m, i in spectrum if (m, i) in CLEAN]
        other = [(m, i) for m, i in spectrum if (m, i) not in CLEAN]
        ax.vlines([m for m, _ in own], 0, [100 * i / base for _, i in own], color=BLUE, lw=3)
        if other:
            ax.vlines([m for m, _ in other], 0, [100 * i / base for _, i in other], color=ORANGE, lw=3)
            ax.text(188.07, 96, "foreign", ha="center")
        ax.vlines([m for m, _ in LIBRARY], [-i for _, i in LIBRARY], 0, color=GREEN, lw=3)
        ax.axhline(0, color=INK, lw=0.8)
        ax.set(xlabel="m/z", xlim=(60, 200), ylim=(-175, 112), yticks=[], title=title)
        s, w, r = (f(spectrum, LIBRARY) for f in (simple_dot_product, weighted_dot_product, reverse_dot_product))
        ax.text(130, -122, f"simple {s:.2f}     weighted {w:.2f}     reverse {r:.2f}", ha="center", va="top")
        ax.spines["left"].set_visible(False)
    axes[0].text(62, 60, "measured")
    axes[0].text(62, -70, "library")
    fig.tight_layout()
    save(fig, "dot-products")


def deconvolution():
    t = np.arange(0, 41)
    first, second, background = gauss(t, 16, 3, 1000), gauss(t, 23, 3, 620), 60 + 3.0 * t
    measured = first + second + background + np.random.default_rng(5).normal(0, 15, len(t))
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.fill_between(t, first, color=BLUE, alpha=0.25, lw=0)
    ax.plot(t, measured, ".", color=INK, ms=6)
    ax.plot(t, first, color=BLUE)
    ax.plot(t, second, color=ORANGE)
    ax.plot(t, background, color=GREEN)
    ax.annotate("measured fragment trace", (19, measured[19]), (24, 1130), va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.text(12, 720, "your compound:\ngoes into its spectrum", ha="right", va="center")
    ax.annotate("neighbour", (25.2, second[25]), (28.5, 600), va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.text(40, 230, "background", ha="right")
    ax.set_ylim(0, 1300)
    bare(ax)
    save(fig, "deconvolution")


def msms_barcode():
    rng = np.random.default_rng(4)
    noise_mz = np.sort(rng.uniform(55, 505, 110))
    noise = rng.uniform(40, 60, len(noise_mz))
    fragments = [(85.03, 260), (127.04, 1000), (145.05, 520), (205.05, 330), (287.06, 740)]
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.vlines(noise_mz, 0, noise, color=INK, lw=1.5)
    ax.vlines([m for m, _ in fragments], 0, [i for _, i in fragments], color=BLUE, lw=3)
    ax.axhline(70, color=ORANGE, lw=1.5, ls="--")
    ax.text(515, 88, "MS/MS abundance cut off: 70", ha="right", va="bottom")
    ax.annotate("barcode: many low ions of nearly\nthe same height, which are noise", (319, 57), (312, 340), ha="left", va="bottom",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.8, relpos=(0.04, 0)))
    ax.annotate("fragments of the compound", (128.5, 930), (150, 930), va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.set(xlabel="m/z", ylabel="Intensity", xlim=(45, 520), ylim=(0, 1080), yticks=[0, 500, 1000])
    save(fig, "msms-barcode")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for draw in (peak_height, smoothing, mass_slices, tail_spike, ladder, gaussian, alignment_window, gap_filling, rt_anchors, dot_products,
                 deconvolution, msms_barcode):
        draw()
    print(*sorted(p.name for p in OUT.glob("*.svg")))
