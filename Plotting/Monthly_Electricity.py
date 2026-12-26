"""Monthly electricity supply and use and daily hydrogen storage level of S2."""

from plotlib import *

A = table("SI_monthly_electricity")
LEVEL = [r["level"] for r in table("SI_hydrogen_level")]
S = [("wind", "Wind", PAL["wind"]), ("pv", "PV", PAL["pv"])]
U = [
    ("el", "Electrolysis & H$_2$ compression", PAL["h2"]),
    ("plant", "Process units", PAL["coal"]),
    ("asu", "Air separation", PAL["asu"]),
    ("batloss", "Battery loss", PAL["bat"]),
    ("curt", "Curtailment", PAL["curt"]),
]


def draw():
    H = 112.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cat(fig.add_axes([0.082, v(64), 0.405, v(43)]))
    b = cat(fig.add_axes([0.585, v(64), 0.405, v(43)]))
    c = cont(fig.add_axes([0.082, v(8), 0.908, v(43)]))
    for ax, sp in ((a, S), (b, U)):
        for i in range(12):
            bars(ax, i, A[i], sp, width=0.7, lw=0.5)
        yt(ax, 0, 600, 150, top=790)
        ax.set_xticks(range(12), MON, fontsize=7.0)
        ax.set_xlim(-0.7, 11.7)
        ax.set_ylabel("Monthly electricity (GWh)")
        inside(ax, patches(sp), "upper right", 2)
    c.plot(np.arange(365) + 0.5, LEVEL, color=PAL["store"], lw=1.1)
    c.set_xlim(0, 365)
    c.set_xticks(MSTART + 15, MON, fontsize=7.0)
    year(c, MSTART)
    yt(c, 0, 100, 25, top=104)
    c.set_ylabel("Daily mean H$_2$ storage level\n(% of working gas)", linespacing=1.2)
    for s in MSTART[1:]:
        c.axvline(s, color="#E3E7EB", lw=0.5, zorder=0)
    for ax, l in ((a, "a"), (b, "b"), (c, "c")):
        panel(ax, l, dx=-34, dy=2)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
