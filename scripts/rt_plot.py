"""rt_plot.py -- one plotting style for every figure of the ray-trace verification."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
# Wavelength colours follow the spectrum.  The set was checked for colour-vision deficiency: worst pair
# OKLab dE 21.8 with normal vision and 10.2 under protan/deutan simulation (targets 15 and 8).  Every
# wavelength also has its own marker shape, so identity never rests on colour alone.
WL_COL = {486: "#257de0", 507: "#00b894", 588: "#f2a600", 656: "#ec4647"}
WL_MARK = {486: "o", 507: "^", 588: "s", 656: "D"}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
GOOD, CRIT = "#0aac23", "#dc3c3d"
DIVERGE = LinearSegmentedColormap.from_list("blue_red", ["#0f4a96", "#257de0", "#9dc8f7", "#efefef",
                                                         "#f5a3a3", "#ec4647", "#a52122"])


def style():
    plt.rcParams.update({
        "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 8.5,
        "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
        "axes.titlesize": 9, "axes.titleweight": "regular", "axes.titlecolor": INK,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "grid.linestyle": "-",
        "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "legend.frameon": False, "legend.fontsize": 7.5, "lines.linewidth": 1.6,
        "figure.dpi": 100, "savefig.dpi": 170,
    })


def bare(ax):
    """Spot-diagram panel: no ticks, a faint frame, equal scale."""
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(GRID)
    ax.set_aspect("equal")


def scale_bar(ax, length, label, lim):
    """Horizontal scale bar in the lower-left corner of a spot panel."""
    x0, y0 = -lim * 0.88, -lim * 0.86
    ax.plot([x0, x0 + length], [y0, y0], color=INK, lw=1.4, solid_capstyle="butt")
    ax.text(x0 + length / 2, y0 + lim * 0.05, label, ha="center", va="bottom", fontsize=6.5, color=INK2)


def save(fig, path):
    fig.savefig(path, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
