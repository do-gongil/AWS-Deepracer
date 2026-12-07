"""Draw the track figures in analysis/.

  raceline_forever_raceway.png   qualifier track + racing line embedded in the reward function
  smile_speedway_obstacles.png   final track + the 3 obstacle positions

Track borders are not in this repository. Download these two files from
https://github.com/aws-deepracer-community/deepracer-race-data/tree/main/raw_data/tracks/npy
into one folder and pass it as the argument:

  2024_reinvent_champ_ccw.npy   (Forever Raceway)
  reInvent2019_track.npy        (Smile Speedway)

Usage: python tools/visualization.py <folder with the npy files>
"""
import ast
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "analysis"
QUALIFIER_REWARD = REPO / "qualifier_forever_raceway" / "reward_function.py"
# (progress along the center line, lane) of the obstacles on the final track
OBSTACLES = ((0.25, "outer"), (0.50, "inner"), (0.75, "outer"))


def load_racing_line(path):
    """Read the `racing_track` list literal out of a reward function file."""
    src = path.read_text(encoding="utf-8")
    start = src.index("[", src.index("racing_track"))
    depth = 0
    for end in range(start, len(src)):
        depth += src[end] == "["
        depth -= src[end] == "]"
        if depth == 0:
            break
    return np.array(ast.literal_eval(src[start:end + 1]))  # rows: x, y, speed, dt


def polygon_area(pts):
    return abs(np.sum(pts[:-1, 0] * pts[1:, 1] - pts[1:, 0] * pts[:-1, 1])) / 2


def draw_track(track):
    """Plot borders and center line. Track rows: center xy, border xy, border xy."""
    a, b = track[:, 2:4], track[:, 4:6]
    outer, inner = (a, b) if polygon_area(a) > polygon_area(b) else (b, a)
    width = np.ptp(outer[:, 0]) + 1
    height = np.ptp(outer[:, 1]) + 1
    fig, ax = plt.subplots(figsize=(10, 10 * height / width + 0.6), dpi=150)
    ax.fill(outer[:, 0], outer[:, 1], color="#e9e9e9", zorder=0)
    ax.fill(inner[:, 0], inner[:, 1], color="white", zorder=1)
    for border in (outer, inner):
        ax.plot(border[:, 0], border[:, 1], color="#555", lw=1.2, zorder=2)
    ax.plot(track[:, 0], track[:, 1], color="#aaa", lw=0.8, ls="--", zorder=2, label="center line")
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    # box on all four sides; ticks point inward, on the left and bottom only
    ax.tick_params(direction="in")
    return fig, ax, outer, inner


def draw_qualifier(track_dir):
    line = load_racing_line(QUALIFIER_REWARD)
    fig, ax, _, _ = draw_track(np.load(track_dir / "2024_reinvent_champ_ccw.npy"))
    closed = np.vstack([line[:, :2], line[:1, :2]])
    segments = np.stack([closed[:-1], closed[1:]], axis=1)
    lc = LineCollection(segments, cmap="viridis", array=line[:, 2], lw=3.5, zorder=3, capstyle="round")
    ax.add_collection(lc)
    ax.scatter(line[:, 0], line[:, 1], s=5, color="black", zorder=4, linewidths=0)
    ax.scatter(*line[0, :2], s=70, facecolor="white", edgecolor="black", zorder=5, label="first point")
    cbar = fig.colorbar(lc, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("target speed (m/s)")
    cbar.ax.tick_params(direction="in")
    ax.legend(loc="center", frameon=False, fontsize=8)
    ax.set_title(f"Qualifier - Forever Raceway: racing line "
                 f"({len(line) - 1} segments, planned lap {line[:, 3].sum():.2f} s)", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "raceline_forever_raceway.png")


def draw_final(track_dir):
    track = np.load(track_dir / "reInvent2019_track.npy")
    fig, ax, outer, inner = draw_track(track)
    center = track[:, :2]
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(center, axis=0), axis=1))]
    ax.scatter(*center[0], s=70, facecolor="white", edgecolor="black", zorder=5, label="start line")
    for k, (progress, lane) in enumerate(OBSTACLES):
        i = np.searchsorted(dist, progress * dist[-1])
        border = outer if lane == "outer" else inner
        pos = (center[i] + border[i]) / 2  # middle of the lane (approximate)
        ax.scatter(*pos, s=130, marker="s", color="#d62728", edgecolor="black", zorder=6,
                   label="obstacle" if k == 0 else None)
        ax.annotate(f"{int(progress * 100)}% · {lane} lane", pos, xytext=(10, 8),
                    textcoords="offset points", fontsize=8)
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax.set_title(f"Final - Smile Speedway with 3 obstacles (track length {dist[-1]:.1f} m)", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "smile_speedway_obstacles.png")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    draw_qualifier(Path(sys.argv[1]))
    draw_final(Path(sys.argv[1]))
