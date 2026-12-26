"""Loads of the process units and plant power of S2 relative to S0."""

from plotlib import *

LOAD, PW = table("SI_process_loads"), table("SI_plant_power", "scenario")
EL = [
    ("press", "Syngas & recycle compression", PAL["wind"]),
    ("o2", "O$_2$ compression", PAL["o2"]),
    ("asu", "Air separation", PAL["asu"]),
    ("refr", "Rectisol refrigeration", PAL["h2"]),
    ("aux", "Pumps, utilities & coal handling", PAL["coal"]),
]


def draw():
    fig = plt.figure(figsize=(DOUBLE, 70 * MM))
    a = cat(fig.add_axes([0.082, 0.28, 0.528, 0.62]))
    b = cat(fig.add_axes([0.717, 0.28, 0.273, 0.62]))
    for i, r in enumerate(LOAD):
        y = 100 * r["ratio"]
        a.bar(i, y, 0.62, color="#7F8C99", edgecolor="white", linewidth=0.6, zorder=3)
        a.annotate(
            f"{y:.0f}",
            (i, y),
            xytext=(0, 1.4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=6.9,
            zorder=5,
        )
    a.set_xticks(range(len(LOAD)), [r["item"].replace("|", "\n") for r in LOAD], fontsize=6.0)
    a.set_xlim(-0.6, len(LOAD) - 0.4)
    yt(a, 0, 100, 25, top=114)
    a.set_ylabel("S2 load per tonne of methanol\nrelative to S0 (%)")
    for i, k in enumerate(("S0", "S2")):
        top, _ = bars(b, i, PW[k], EL, width=0.5)
        b.annotate(
            f"{top:.3f}",
            (i, top),
            xytext=(0, 1.4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=6.9,
            zorder=5,
        )
    b.set_xticks([0, 1], ["S0", "S2"])
    b.set_xlim(-0.6, 1.6)
    yt(b, 0, 1, 0.25, top=1.1, fmt=lambda z: f"{z:.2f}")
    b.set_ylabel("Plant electricity use without\nelectrolysis (MWh/t)")
    centred(fig, patches(EL), 5, 0.085, fontsize=6.9, columnspacing=1.2)
    panel(a, "a", dx=-34)
    panel(b, "b", dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
