"""Shared styling for the published figures."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

CRITICAL = "#a74928"
CONTROL = "#17687b"
REINFORCEMENT = "#16704a"
REFERENCE = "#526773"
GRID = "#e1e8eb"
TEXT = "#183545"
ADDITIONAL = "#b8860b"


def german_number(value, decimals=0):
    return f"{value:.{decimals}f}".replace(".", ",")


def make_figure(*, wide=True, **kwargs):
    figure = Figure(figsize=(8.8, 3.3) if wide else (6.5, 4.2),
                    dpi=160, facecolor="white", **kwargs)
    FigureCanvasAgg(figure)
    return figure


def style_axes(axes, axis):
    axes.set_axisbelow(True)
    axes.grid(axis=axis, color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axes.spines[side].set_color(GRID)
    axes.tick_params(axis="both", length=0, pad=6, labelsize=11, labelcolor=TEXT)
    scale = axes.xaxis if axis == "x" else axes.yaxis
    scale.set_major_formatter(FuncFormatter(lambda number, _: german_number(number)))


def variant_legend(figure, axes):
    """Keep variant markers on a single line at report print size."""
    pairs = [(h, s) for h, s in zip(*axes.get_legend_handles_labels()) if s != "Nennstrom"]
    handles, labels = zip(*pairs)
    figure.legend(handles, [s.replace("Ladeschwelle ", "") for s in labels],
                  loc="lower center", ncol=len(pairs), frameon=False, fontsize=11,
                  handlelength=1, handletextpad=0.35, columnspacing=1.3, borderaxespad=0)


def rating_line(axes, *, horizontal=False):
    draw_line = axes.axhline if horizontal else axes.axvline
    draw_line(100, linestyle="--", color=REFERENCE, linewidth=1, label="Nennstrom")
