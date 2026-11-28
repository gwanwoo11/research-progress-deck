"""Matplotlib helpers for figures fitted to a slide slot."""
from pathlib import Path

import matplotlib
from PIL import Image

matplotlib.use("Agg")
from matplotlib import pyplot as plt

# Defaults for progress_review_blank.pptx. Supply the target deck's colors for
# each role when working with a different template.
PALETTE = {
    "primary": "#28558B",
    "secondary": "#5B9BD5",
    "light": "#E7E6E6",
    "pale": "#FFFFFF",
    "grey": "#A5A5A5",
    "dark_grey": "#44546A",
    "alert": "#ED7D31",
    "grid": "#E7E6E6",
    "foreground": "#000000",
    "background": "#FFFFFF",
}


def style_context(palette=None, font_family=None, font_size=10):
    """Apply slide figure defaults to plotting calls within the returned context."""
    colors = {**PALETTE, **(palette or {})}
    return plt.rc_context({
        "font.family": font_family or ["Arial", "DejaVu Sans"],
        "font.size": font_size,
        "text.color": colors["foreground"],
        "axes.labelcolor": colors["foreground"],
        "axes.edgecolor": colors["foreground"],
        "xtick.color": colors["foreground"],
        "ytick.color": colors["foreground"],
        "axes.unicode_minus": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": colors["grid"],
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "axes.facecolor": colors["background"],
        "figure.facecolor": colors["background"],
    })


def slot_figure(width_in, height_in, rows=1, cols=1, *, palette=None,
                font_family=None, font_size=10, **kwargs):
    """Create axes at the picture slot's physical size."""
    with style_context(palette, font_family, font_size):
        return plt.subplots(rows, cols, figsize=(width_in, height_in), dpi=220, **kwargs)


def mark_events(ax, times, label, color=None, style="--", marker_y=None, *, palette=None):
    """Draw one marker per supplied event time without changing the input time origin."""
    color = color or (palette or {}).get("dark_grey", PALETTE["dark_grey"])
    times = list(times)
    for index, time in enumerate(times):
        ax.axvline(time, color=color, ls=style, lw=1.0, label=label if index == 0 else None, zorder=1)
    if marker_y is not None and times:
        ax.plot(times, [marker_y] * len(times), ls="none", marker="v", color=color, ms=5, zorder=3)


def save(fig, path, preview_dir=None, preview_max=2400):
    """Save a slot-sized chart and optionally a raster preview of a raster output."""
    path = Path(path)
    try:
        with plt.rc_context({"savefig.bbox": None}):
            fig.savefig(path, dpi=220, facecolor=fig.get_facecolor())
    finally:
        plt.close(fig)
    if preview_dir is not None:
        preview_dir = Path(preview_dir)
        preview_dir.mkdir(parents=True, exist_ok=True)
        preview = preview_dir / path.name
        if preview.resolve() == path.resolve():
            raise ValueError("preview directory must differ from the output directory")
        with Image.open(path) as image:
            image.thumbnail((preview_max, preview_max))
            image.save(preview)
        return preview
    return path
