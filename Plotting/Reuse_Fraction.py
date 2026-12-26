"""Load of the synthesis loop, cost, and carbon intensity against the share of reused CO2."""

from si_common import *

P = [money(r, "LCOM", *COST) for r in table("SI_reuse_share")]
S4 = next(r for r in P if r["case"] == "S4")
P = [r for r in P if r["case"] != "S4"]


def draw():
    H = 88.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cont(fig.add_axes([X3[0], v(22), W3, v(60)]))
    b, c = (cat(fig.add_axes([x, v(22), W3, v(60)])) for x in X3[1:])
    xs = [float(p["case"].rstrip("%")) for p in P]
    a.axhspan(100, 176, fc="#F4F1EC", zorder=0)
    for key, co, mk, l in (
        ("feed", PAL["wind"], "o", "Reactor feed, 180 °C"),
        ("comp", PAL["pv"], "s", "Recycle compressor, 180 °C"),
    ):
        a.plot(
            xs,
            [p[key] for p in P],
            color=co,
            marker=mk,
            ms=3.8,
            mfc="white",
            mec=co,
            mew=1.0,
            lw=1.2,
            label=l,
            zorder=3,
        )
    a.plot(
        [100],
        [S4["feed"]],
        marker="D",
        ms=5.2,
        mfc=PAL["ccs"],
        mec=INK,
        mew=0.8,
        ls="none",
        label="S4, 188 °C",
        zorder=5,
    )
    a.axhline(100, color=INK, lw=0.7, ls=(0, (4, 2)), label="S0 load", zorder=2)
    a.set_ylabel("Load per tube relative to S0 (%)")
    a.set_xlim(-5, 105)
    a.set_xticks([0, 25, 50, 75, 100])
    yt(a, 60, 160, 20, top=176, fmt=g1)
    a.tick_params(axis="x", pad=6.3)
    a.set_xlabel("CO$_2$ reuse fraction (%)")
    a.legend(loc="upper left", fontsize=6.9, handlelength=1.6)
    for i, p in enumerate(P):
        top, _ = bars(b, i, p, CLS, width=0.72, inner=230 * K_, fs=6.2)
        b.text(i, top + 50 * K_, th(p["LCOM"]), ha="center", va="bottom", fontsize=FK)
        c.bar(i, p["CI"], 0.72, color=PAL["coal"], edgecolor="white", linewidth=0.6, zorder=3)
        c.text(i, p["CI"] + 0.006, f"{p['CI']:.3f}", ha="center", va="bottom", fontsize=FK)
    for ax in (b, c):
        ax.set_xticks(range(5), [f"{x:.0f}" for x in xs])
        ax.set_xlim(-0.6, 4.6)
        ax.set_xlabel("CO$_2$ reuse fraction (%)")
    yt(b, 0, *C((4000, 1000), (600, 150)), top=4500 * K_)
    b.set_ylabel(TCOST)
    yt(c, 0, 0.3, 0.1, top=0.36, fmt=lambda z: f"{z:.1f}")
    c.set_ylabel(TCI)
    centred(fig, patches(C6), 6, v(9.0), columnspacing=1.2)
    for ax, l in ((a, "a"), (b, "b"), (c, "c")):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
