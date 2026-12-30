"""Fig. 5. Capacities, process-unit loads, storage, and initial investment."""

from plotlib import *

KI = K_ * C(1e-3, 1.0)
CAP = table("capacity", "scenario")
INV = {
    k: {a: b * KI if isinstance(b, float) else b for a, b in r.items()}
    for k, r in table("investment", "scenario").items()
}
M = {k: r["M"] for k, r in table("scenarios", "scenario").items()}
IV = [
    ("gasif", "Coal preparation & gasification", PAL["coal"]),
    ("shift", "Water-gas shift", SHIFT),
    ("asu", "Air separation", ASU),
    ("rect", "Rectisol", RECT),
    ("syn", "Methanol synthesis & distillation", SYN),
    ("ccs", "CO$_2$ capture", PAL["ccs"]),
    ("wind", "Wind", PAL["wind"]),
    ("pv", "PV", PAL["pv"]),
    ("el", "Electrolyser", PAL["h2"]),
    ("battery", "Battery", PAL["bat"]),
    ("store", "H$_2$/O$_2$ storage & compression", PAL["store"]),
]


def draw():
    H = 160.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    XL, XR, W = 0.082, 0.558, 0.382
    w = 0.445
    a, b = (cat(fig.add_axes([X, v(101), W, v(52)])) for X in (XL, XR))
    cs = [cat(fig.add_axes([XL, v(28 + 14.2 * j), W, v(12.6)])) for j in (3, 2, 1, 0)]
    d = cat(fig.add_axes([XR, v(28), W, v(55.2)]))
    for i, k in enumerate(L6):
        cp = CAP[k]
        x1, x2 = i - w / 2 - 0.01, i + w / 2 + 0.01
        top, _ = bars(a, x1, cp, [("W", "", PAL["wind"]), ("PV", "", PAL["pv"])], width=w, inner=150, fs=5.5)
        a.text(x1, top + 30, th(top), ha="center", va="bottom", fontsize=FT)
        if cp["E"] > 0.5:
            a.bar(x2, cp["E"], w, color=PAL["h2"], edgecolor="white", linewidth=0.6, zorder=3)
            a.text(x2, cp["E"] + 30, th(cp["E"]), ha="center", va="bottom", fontsize=5.9)
        for ax, u, co, t in zip(
            cs, ("B", "tank", "o2tank", "lox_X"), (PAL["bat"], PAL["store"], O2, LOX), (2000, 2100, 1000, 12500)
        ):
            if cp[u] > 0.5:
                ax.bar(i, cp[u], 0.54, color=co, edgecolor="white", linewidth=0.6, zorder=3)
                ax.text(i, cp[u] + 0.02 * t, th(cp[u]), ha="center", va="bottom", fontsize=FT)
            else:
                ax.text(i, 0.02 * t, "–", ha="center", va="bottom", fontsize=7.4, color=PAL["grey"])
    for i, k in enumerate(ORDER):
        vals = (
            100,
            100 * CAP[k]["shift_in_service"],
            100 * CAP[k]["asu"] / CAP["S0"]["asu"],
            100 * CAP[k]["tubes"] / CAP["S0"]["tubes"],
        )
        for j, (z, co) in enumerate(zip(vals, (PAL["coal"], SHIFT, ASU, SYN))):
            x = i + (j - 1.5) * 0.205
            if z:
                b.bar(x, z, 0.19, color=co, edgecolor="white", linewidth=0.4, zorder=3)
            if (j == 3 and z > 101) or (j == 2 and abs(z - 100) > 1) or not z:
                b.text(
                    x - (0.085 if j == 2 and 0 < z < 100 else 0.0),
                    z + 3,
                    f"{z:.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=6.0,
                )
        t, _ = bars(d, i, INV[k], IV, width=0.62)
        d.text(i, t + 250 * KI, f"{t:.{C(1, 0)}f}", ha="center", va="bottom", fontsize=FT)
    yt(a, 0, 3000, 1000, top=3700)
    a.set_ylabel("Capacity (MW)")
    inside(a, [P_(PAL["wind"], "Wind"), P_(PAL["pv"], "PV"), P_(PAL["h2"], "Electrolyser")], "upper left", 3)
    yt(b, 0, 200, 50, top=270)
    b.set_ylabel("Unit capacity in service (% of S0)")
    inside(
        b,
        [
            P_(PAL["coal"], "Gasifier"),
            P_(SHIFT, "Water-gas shift"),
            P_(ASU, "Air separation"),
            P_(SYN, "Methanol reactor"),
        ],
        "upper left",
        2,
    )
    yt(cs[0], 0, 1200, 600, top=2000)
    yt(cs[1], 0, 1200, 600, top=2100)
    yt(cs[2], 0, 600, 300, top=1000)
    yt(cs[3], 0, 8000, 4000, top=12500)
    yt(d, 0, *C((20, 5), (3000, 1000)), top=26200 * KI, fmt=g1)
    d.set_ylabel(f"Initial investment ({C('billion CNY', 'MUSD')})")
    d.tick_params(axis="y", right=False, which="both")
    r = d.twinx()
    ui = [1e6 * sum(z for z in INV[k].values() if isinstance(z, float)) / M[k] for k in ORDER]
    ring(r.plot(range(8), ui, marker="D", ms=4.7, mfc="white", mec=ACC, mew=1.25, ls="none", zorder=7)[0])
    r.set_ylim(0, 31800 * KI)
    r.set_yticks(C([0, 10, 20, 30], [0, 1000, 2000, 3000, 4000]))
    r.spines["right"].set_color(ACC)
    r.spines["right"].set_linewidth(0.85)
    r.tick_params(axis="y", colors=ACC, direction="in", labelsize=7.4, pad=C(3.5, 2.3))
    r.set_ylabel(f"Investment per annual tonne ({C('10$^3$ CNY per t/a', 'USD per t/y')})", fontsize=7.6, color=ACC, labelpad=C(3.5, 2.4))
    for i, u in enumerate(ui):
        r.text(
            i,
            u + 1050 * KI,
            f"{u:.{C(1, 0)}f}",
            ha="center",
            va="bottom",
            fontsize=5.9,
            fontweight="bold",
            color=ACC,
            zorder=8,
        )
    lg = d.legend(
        handles=[
            Line2D(
                [],
                [],
                marker="D",
                ms=4.3,
                mfc="white",
                mec=ACC,
                mew=1.25,
                ls="none",
                label="Per annual tonne (right axis)",
            )
        ],
        loc="upper left",
        fontsize=6.6,
        borderaxespad=0.4,
        handletextpad=0.25,
    )
    [t.set_color(ACC) for t in lg.get_texts()]
    for ax, l in zip(cs, ("Battery\n(MWh)", "H$_2$ tank\n(t)", "O$_2$ gas\n(t)", "O$_2$ liquid\n(t)")):
        ylab2(ax, *l.split("\n"))
    for ax, ks, sub in (
        (a, L6, 1),
        (cs[0], L6, 0),
        (cs[1], L6, 0),
        (cs[2], L6, 0),
        (cs[3], L6, 1),
        (b, ORDER, 1),
        (d, ORDER, 1),
    ):
        ax.set_xticks(range(len(ks)), xl(ks) if sub else [""] * len(ks), linespacing=1.15, fontsize=6.8)
        ax.set_xlim(*((-0.62, len(ks) - 0.38) if ks is ORDER else (-0.56, len(ks) - 0.44)))
    centred(fig, patches(IV), 4, v(15.5), fontsize=6.9)
    for ax, l in ((a, "a"), (b, "b"), (cs[0], "c"), (d, "d")):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
