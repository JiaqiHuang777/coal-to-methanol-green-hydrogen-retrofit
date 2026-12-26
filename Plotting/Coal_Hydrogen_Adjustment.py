"""Fixed, weekly, and hourly adjustment of the coal-to-hydrogen ratio."""

from plotlib import *

MODE = table("adjustment_modes", "case")
DAY = table("adjustment_daily")
g = lambda c: np.array([r[c] for r in DAY], float)
STYLE = [
    ("Fixed", PAL["mode_fixed"], 1.1, 2.1),
    ("Weekly", PAL["mode_weekly"], 1.1, 2.3),
    ("Hourly", PAL["mode_hourly"], 0.8, 2.2),
]


def draw():
    H = 134.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    X3, W3 = (0.072, 0.402, 0.732), 0.252
    a, b, c = (cat(fig.add_axes([x, v(91), W3, v(37.5)])) for x in X3)
    d = cont(fig.add_axes([0.072, v(41), 0.912, v(31)]))
    e = cont(fig.add_axes([0.072, v(5.5), 0.912, v(32)]))
    NONE = dict(facecolor="white", edgecolor=INK, linewidth=0.9, ls=(0, (3, 1.6)), gid="outline")
    DIRECT = dict(facecolor=PAL["coal"], edgecolor="white", linewidth=0.6)
    cases = [("S2", NONE)] + [(n, dict(facecolor=co, edgecolor="white", linewidth=0.6)) for n, co, _, _ in STYLE]
    cost = {n: money(MODE[n]) for n, _ in cases}
    for i, (n, sty) in enumerate(cases):
        z = MODE[n]
        a.bar(i, z["tank"], 0.62, zorder=3, **sty)
        a.text(i, z["tank"] + 14, th(z["tank"]), ha="center", va="bottom", fontsize=FK)
        top, _ = bars(b, i, cost[n], C8, width=0.62, inner=230 * K_)
        b.text(i, top + 50 * K_, th(cost[n]["LCOM"]), ha="center", va="bottom", fontsize=FK)
        c.bar(i, z["CI"], 0.62, zorder=3, **(DIRECT if i else sty))
        c.text(
            i, (max(z["CI"], 1.405) if i else z["CI"]) + 0.025, f"{z['CI']:.2f}", ha="center", va="bottom", fontsize=FK
        )
    c.axhline(1.40, color=MUTED, lw=0.75, ls=(0, (3, 2)), zorder=5)
    for ax, l in ((a, "H$_2$ storage, working gas (t)"), (b, TCOST), (c, TCI)):
        ax.axvline(0.5, color=MUTED, lw=0.6, ls=(0, (2, 2)), zorder=1)
        ax.set_xticks(range(4), [n for n, _ in cases])
        ax.set_xlim(-0.56, 3.56)
        ax.set_ylabel(l)
    yt(a, 0, 1200, 300, top=1360)
    yt(b, 0, *C((4000, 1000), (600, 150)), top=4400 * K_)
    yt(c, 0, 1.5, 0.5, top=1.75, fmt=lambda z: f"{z:.1f}")
    x = np.arange(365) + 0.5
    for n, co, lw, z in STYLE:
        d.step(x, g(f"h2_{n}"), where="mid", color=co, lw=lw, zorder=z)
        e.plot(x, g(f"tank_{n}"), color=co, lw=lw, zorder=z)
    d.axhline(g("h2_S2").mean(), color=INK, lw=0.8, ls=(0, (4, 2)))
    e.plot(x, g("tank_S2"), color=INK, lw=0.8, ls=(0, (4, 2)), zorder=1)
    tc, tw = g("tank_Fixed"), g("tank_Weekly")
    e.fill_between(x, tw, tc, where=tc > tw, color=PAL["mode_fixed"], alpha=0.16, lw=0, zorder=1)
    w0 = int(np.convolve(g("renewable_S2"), np.ones(30) / 30, "valid").argmin())
    for ax in (d, e):
        ax.axvspan(w0, w0 + 30, fc="#EEF0F3", lw=0, zorder=0)
    ins = cont(e.inset_axes([0.12, 0.275, 0.35, 0.52]))
    a0, a1 = 255, 318
    w = slice(a0, a1)
    for n, co, lw, z in STYLE:
        ins.plot(x[w], g(f"tank_{n}")[w], color=co, lw=lw + 0.2, zorder=z)
    ins.axvspan(w0, w0 + 30, fc="#EEF0F3", lw=0, zorder=0)
    ins.set_xlim(a0, a1)
    ins.set_xticks([258, 273, 288, 304], ["16 Sep", "1 Oct", "16 Oct", "1 Nov"], fontsize=6.4)
    yt(ins, 0, 200, 100, bot=-8, top=208)
    ins.tick_params(labelsize=6.4)
    ins.tick_params(axis="x", length=2, direction="out", top=False)
    months(d, labels=False)
    months(e)
    d.set_ylabel("H$_2$ addition,\ndaily mean (t/h)", linespacing=1.1)
    yt(d, 0, 8, 2, bot=-0.25, top=8.4, fmt=g1)
    e.set_ylabel("Stored H$_2$ (t)")
    yt(e, 0, 1200, 300, bot=-30, top=1360)
    for ax, l in zip((a, b, c, d, e), "abcde"):
        panel(ax, l, dx=-34)
    centred(
        fig,
        patches([k for k in C8 if any(abs(cost[n].get(k[0]) or 0.0) > 0.5 * K_ for n, _ in cases)]),
        4,
        v(84.5),
        x=0.528,
        columnspacing=1.2,
    )
    inside(e, [Ln(INK, "S2", 0.9, (0, (4, 2)))] + [Ln(co, n) for n, co, _, _ in STYLE], "upper left", 4,
           frameon=True, facecolor="white", edgecolor="none", framealpha=1)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
