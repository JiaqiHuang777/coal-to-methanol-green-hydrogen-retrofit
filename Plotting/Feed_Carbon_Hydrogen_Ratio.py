"""Cost, carbon intensity, and abatement cost along the carbon-to-hydrogen ratio of the feed."""

from plotlib import *

CLS = [k for k, _, _ in C8]
CH = [money(r, "LCOM", "AC", *CLS) for r in table("feed_ratio")]
S0 = table("scenarios", "scenario")["S0"]
C0 = money(table("cost_breakdown", "case")["S0"])


def line(ax, x, y, fmt, dy):
    ax.plot(x, y, color=INK, lw=1.0, marker="o", ms=3.6, mfc="white", mec=INK, mew=0.9, zorder=5)
    for p, q, s in zip(x, y, np.broadcast_to(dy, y.shape)):
        ax.text(p, q + s, fmt(q), ha="center", va="bottom", fontsize=FK)


def draw():
    H = 108.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cont(fig.add_axes([XL2, v(47), 0.505, v(46)]))
    b = cont(fig.add_axes([XL2, v(20.5), 0.505, v(22)]))
    c = cat(fig.add_axes([0.705, v(20.5), 0.277, v(72.5)]))
    x = np.array([p["CH"] for p in CH])
    tot = np.array([p["LCOM"] for p in CH])
    spec = [k for k in C8 if any(p[k[0]] > 0.5 * K_ for p in CH)]
    a.stackplot(
        x,
        *[np.array([p[s] for p in CH]) for s, _, _ in spec],
        colors=[q for _, _, q in spec],
        edgecolor="white",
        linewidth=0.45,
        zorder=2,
    )
    a.plot([x[0], x[-1]], [tot[0]] * 2, color=INK, lw=0.75, ls=(0, (3.2, 1.8)), zorder=2.5)
    line(
        a,
        x,
        tot,
        th,
        np.where((tot < tot[0]) & (tot > tot[0] - 300 * K_) & (np.arange(5) < 3), tot[0] - tot + 60 * K_, 85 * K_),
    )
    line(b, x, np.array([p["CI"] for p in CH]), lambda z: f"{z:.2f}", 0.09)
    for ax in (a, b):
        ax.set_xlim(1.45, 0.20)
        ax.set_xticks([1.4, 1.2, 1.0, 0.8, 0.6, 0.4])
    a.tick_params(labelbottom=False)
    a.tick_params(axis="x", top=False)
    b.tick_params(axis="x", pad=6.3)
    t = a.secondary_xaxis("top")
    t.set_xticks(x, [f"{p['case']}\n{p['M'] / 1e3:.0f}" for p in CH], linespacing=1.2)
    t.tick_params(direction="in", length=3, labelsize=7.4)
    yt(a, 0, *C((4000, 1000), (600, 150)), top=4500 * K_)
    a.set_ylabel(TCOST)
    yt(b, 0, 2.0, 1.0, top=2.5, fmt=g1)
    b.set_ylabel("Carbon intensity\n(t CO$_2$e/t)", linespacing=1.2)
    b.set_xlabel("Carbon-to-hydrogen ratio of the feed (atomic)")
    A = [k for k in C8 if k[0] not in ("carbon", "ccs")]
    c.axhline(0, color=INK, lw=0.6, zorder=4)
    for i, p in enumerate(CH):
        dc = S0["CI"] - p["CI"]
        parts = {k: (p[k] - C0[k]) / dc for k, _, _ in A}
        assert abs(sum(parts.values()) - p["AC"]) < 0.6, p["case"]
        pos, _ = bars(c, i, parts, A, width=0.56)
        ring(c.plot([i], [p["AC"]], **DIA)[0])
        c.text(i, pos + 30 * K_, th(p["AC"]), ha="center", va="bottom", fontsize=FK)
    c.set_xticks(range(5), [p["case"] for p in CH])
    c.set_xlim(-0.6, 4.6)
    yt(c, *C((-500, 1500, 500), (-80, 240, 80)), bot=-750 * K_, top=1750 * K_)
    c.set_ylabel(f"Average abatement cost relative to S0\n({CUR}/t CO$_2$e)", linespacing=1.2, labelpad=1.0)
    panel(a, "a", dx=-34, dy=24)
    panel(b, "b", dx=-34, dy=4.5)
    panel(c, "c", dx=-34, dy=24)
    centred(fig, patches([k for k in C8 if k in spec or k in A]) + [NET("Net value (c)")], 5, v(9.5), x=0.53)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
