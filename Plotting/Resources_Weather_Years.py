"""Capacity factors, full-load hours, and weather years."""

from si_common import *

CF, W = table("SI_capacity_factor"), table("SI_weather_years")


def draw():
    H = 138.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a, b, c, d = (cat(fig.add_axes([x, v(y), W2, v(45)])) for y in (86, 25) for x in (XL2, XR2))
    S2 = X["S2"]
    for i, r in enumerate(CF):
        a.bar(i - 0.2, r["wind"], 0.38, color=PAL["wind"], edgecolor="white", linewidth=0.5, zorder=3)
        a.bar(i + 0.2, r["pv"], 0.38, color=PAL["pv"], edgecolor="white", linewidth=0.5, zorder=3)
    a.set_xticks(range(12), MON, fontsize=7.0)
    a.set_xlim(-0.7, 11.7)
    yt(a, 0, 40, 10, top=46)
    a.set_ylabel("Monthly mean capacity factor (%)")
    inside(a, [P_(PAL["wind"], "Wind"), P_(PAL["pv"], "PV")], "upper right", 2)
    HRS = [("0.9×", "res_090"), ("1.0×", "S2"), ("1.1×", "res_110"), ("1856/1419 h", "res_policy")]
    for i, (_, k) in enumerate(HRS):
        top, _ = bars(b, i, X[k], CLS, width=0.56)
        b.text(i, top + 45 * K_, th(X[k]["LCOM"]), ha="center", va="bottom", fontsize=6.6)
    b.set_xticks(range(4), [l for l, _ in HRS], fontsize=7.0)
    b.set_xlim(-0.6, 3.6)
    b.set_xlabel("Wind & PV full-load hours")
    base = next(w for w in W if w["year"] == 2025)
    own = {k: S2[k] for k in COST if k != "carbon"}
    for i, w in enumerate(W):
        f = (w["LCOM"] - 100 * w["CI"] - 450 * w["buy"]) * K_ / sum(own.values())
        p = {k: z * f for k, z in own.items()} | dict(carbon=100 * w["CI"] * K_, power=450 * w["buy"] * K_ if 450 * w["buy"] >= 0.5 else 0.0)
        top, _ = bars(c, i, p, CLS, width=0.68)
        if abs(w["LCOM"] - base["LCOM"]) > 30 or w is base:
            c.text(i, top + 45 * K_, th(w["LCOM"] * K_), ha="center", va="bottom", fontsize=6.6)
        top, _ = bars(
            d,
            i,
            dict(a=w["s1"], b=w["s2"] if w["s2"] >= 5e-4 else 0.0),
            [("a", "", PAL["coal"]), ("b", "", PAL["power"])],
            width=0.68,
        )
        d.text(i, top + 0.006, f"{w['CI']:.3f}", ha="center", va="bottom", fontsize=6.6)
    for ax in (b, c):
        yt(ax, 0, *C((4000, 1000), (600, 150)), top=4600 * K_)
        ax.set_ylabel(TCOST)
    yt(d, 0, 0.4, 0.1, top=0.48, fmt=lambda z: f"{z:.1f}")
    d.set_ylabel(TCI)
    inside(
        d, [P_(PAL["coal"], "Direct process emissions"), P_(PAL["power"], "Purchased electricity")], "upper right", 2
    )
    for ax in (c, d):
        ax.set_xticks(range(len(W)), [f"{w['year']:.0f}" for w in W], fontsize=7.0)
        ax.set_xlim(-0.6, len(W) - 0.4)
        ax.set_xlabel("Weather year")
    centred(fig, patches(C6), 3, v(11))
    for ax, l in ((a, "a"), (b, "b"), (c, "c"), (d, "d")):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
