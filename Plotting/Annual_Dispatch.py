"""Power, hydrogen, and storage over the year, annual electricity balance, and oxygen supply."""

from plotlib import *

DAY = {}
for r in table("dispatch_daily"):
    DAY.setdefault(r["scenario"], []).append(r)
DAY = {
    k: {c: np.array([x[c] or 0.0 for x in rows], float) for c in rows[0] if c != "scenario"} for k, rows in DAY.items()
}
E, OX, M = (
    table("electricity", "scenario"),
    table("oxygen_supply", "scenario"),
    {k: r["M"] for k, r in table("scenarios", "scenario").items()},
)


def roll(z, n=7):
    z = np.r_[z[-3:], z, z[:3]]
    return np.convolve(z, np.ones(n) / n, "valid")


def draw():
    H = 181.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    X, W = (0.118, 0.433, 0.742), 0.246
    top0, hh, gy = 175.0, 15.9, 1.5
    x = np.arange(365) + 0.5
    R7 = ["S0C"] + L6
    first = {}
    stack = lambda ax, ys, cols: [p.set(linewidth=0.35, edgecolor="white") for p in ax.stackplot(x, *ys, colors=cols)]
    for r, k in enumerate(R7):
        y0 = top0 - r * (hh + gy) - hh
        pos = lambda j: [X[j], v(y0), W, v(hh)]
        a = cont(fig.add_axes(pos(0)))
        first.setdefault("a", a)
        axs = [a]
        g = DAY[k]
        if k == "S0C":
            stack(a, [g["grid"]], [PAL["power"]])
            stack(a, [-g["process"], -g["asu"], -g["capture"]], [PAL["coal"], PAL["asu"], PAL["ccs"]])
        else:
            gen = roll(g["wind"] + g["pv"])
            stack(
                a, [100 * roll(g[c]) / gen for c in ("wind", "pv", "discharge")], [PAL["wind"], PAL["pv"], PAL["bat"]]
            )
            U = [
                (g[c], co)
                for c, co in (
                    ("process", PAL["coal"]),
                    ("asu", PAL["asu"]),
                    ("capture", PAL["ccs"]),
                    ("electrolysis", PAL["h2"]),
                    ("curtailed", PAL["curt"]),
                    ("charge", PAL["bat"]),
                )
                if g[c].sum() > 1e-3
            ]
            stack(a, [-100 * roll(y) / gen for y, _ in U], [c for _, c in U])
            if any(0 < u.sum() < 0.08 * (g["wind"] + g["pv"]).sum() for u in (g["asu"], g["capture"])):
                [p.set_linewidth(0) for p in a.collections[-len(U) :][:3]]
            if k != "S1":
                b = cont(fig.add_axes(pos(1)))
                first.setdefault("b", b)
                axs.append(b)
                dm, out = roll(g["h2_demand"]), roll(g["h2_from_tank"])
                stack(b, [100 * (dm - out) / dm, 100 * out / dm], [PAL["h2"], PAL["store"]])
                b.set_ylim(0, 112)
                b.set_yticks([0, 50, 100])
            c = cont(fig.add_axes(pos(2)))
            first.setdefault("c", c)
            axs.append(c)
            c.plot(x, g["battery_level"], color=PAL["bat"], lw=0.6, alpha=0.75)
            c.set_ylim(0, 112)
            c.set_yticks([0, 50, 100])
            for col, co, lw in (
                ("o2_gas_level", O2, 0.7),
                ("h2_level", PAL["store"], 1.3),
                ("o2_liquid_level", LOX, 1.2),
            ):
                if g[col].any():
                    c.plot(x, g[col], color=co, lw=lw)
        a.axhline(0, color=INK, lw=0.6)
        a.set_ylim(-145, 145)
        a.set_yticks([-100, 0, 100])
        a.yaxis.set_major_formatter(plt.FuncFormatter(lambda z, _: f"{abs(z):g}"))
        for ax in axs:
            ax.set_xlim(0, 365)
            ax.set_xticks(MSTART[::2] + 15, MON[::2] if r == 6 else [""] * 6)
            year(ax, MSTART, 1.8)
        yc = y0 + hh / 2
        fig.text(0.004, v(yc + 1.9), "S0" if k == "S0C" else k, ha="left", va="center", fontsize=8.4, fontweight="bold")
        fig.text(0.004, v(yc - 1.9), sub2(k), ha="left", va="center", fontsize=6.6)
    mid = lambda n: top0 - n * (hh + gy) - ((7 - n) * (hh + gy) - gy) / 2
    for x_, n, l in (
        (0.077, 0, "Power supply (up) and use (down) (% of supply)"),
        (0.392, 2, "H$_2$ supply (% of demand)"),
        (0.700, 1, "Storage level (% of capacity)"),
    ):
        fig.text(x_, v(mid(n)), l, rotation=90, ha="center", va="center", fontsize=8.0)
    fig.legend(
        handles=[
            P_(PAL["wind"], "Wind"),
            P_(PAL["pv"], "PV"),
            P_(PAL["power"], "Grid"),
            P_(PAL["bat"], "Battery"),
            P_(PAL["coal"], "Process units"),
            P_(PAL["asu"], "Air separation"),
            P_(PAL["h2"], "Electrolysis, H$_2$/O$_2$ compression"),
            P_(PAL["ccs"], "CO$_2$ capture"),
            P_(PAL["curt"], "Curtailed"),
            P_(PAL["store"], "H$_2$ tank"),
        ],
        loc="upper left",
        bbox_to_anchor=(X[1] - 0.004, v(top0 + 0.5)),
        ncols=1,
        fontsize=7.2,
        labelspacing=0.30,
        borderpad=0,
    )
    lb = Ln(PAL["bat"], "Battery", 0.6)
    lb.set_alpha(0.75)
    fig.legend(
        handles=[
            Ln(PAL["store"], "H$_2$ tank", 1.3),
            Ln(O2, "O$_2$ tank, gas", 0.7),
            Ln(LOX, "O$_2$ tank, liquid", 1.2),
            lb,
        ],
        loc="upper left",
        bbox_to_anchor=(X[2] - 0.004, v(top0 + 0.5)),
        ncols=1,
        fontsize=7.2,
        labelspacing=0.30,
        borderpad=0,
    )
    d = cat(fig.add_axes([XL2, v(12.5), 0.50, v(29.5)]))
    e = cat(fig.add_axes([0.665, v(12.5), X[2] + W - 0.665, v(29.5)]))
    f1 = lambda w: f"{w:.0f}"
    for i, k in enumerate(ORDER):
        z = E[k]
        T = z["annual_grid"] + z["annual_wind"] + z["annual_pv"]
        bars(
            d,
            i - 0.205,
            {c: 100 * z[f"annual_{c}"] / T for c in ("grid", "wind", "pv")},
            [("grid", "", PAL["power"]), ("wind", "", PAL["wind"]), ("pv", "", PAL["pv"])],
            width=0.395,
            inner=9,
            fmt=f1,
            fs=5.6,
        )
        p = {c: 100 * z[f"use_{c}"] * M[k] / T for c in ("plant", "asu", "ccs", "el")} | dict(
            loss=100 * z["annual_bat"] / T, curt=100 * z["annual_curt"] / T
        )
        bars(
            d,
            i + 0.205,
            p,
            [
                ("plant", "", PAL["coal"]),
                ("asu", "", PAL["asu"]),
                ("ccs", "", PAL["ccs"]),
                ("el", "", PAL["h2"]),
                ("loss", "", PAL["bat"]),
                ("curt", "", PAL["curt"]),
            ],
            width=0.395,
            inner=9,
            fmt=lambda w, p=p: f"{w:.1f}" if w == p["curt"] else f1(w),
            fs=5.6,
        )
        o = OX[k]["annual_kt"]
        own = OX[k]["asu"] < 0.5
        bars(
            e,
            i,
            {c: o * OX[k][c] for c in ("asu", "direct", "gas", "liquid")},
            [("asu", "", PAL["asu"]), ("direct", "", PAL["h2"]), ("gas", "", O2), ("liquid", "", LOX)],
            width=0.66,
            inner=45 if own else None,
            fmt=lambda w, t=o: f"{100 * w / t:.0f}%",
            fs=5.8,
        )
        e.text(i, o + 9, f"{o:.0f}", ha="center", va="bottom", fontsize=FT)
    yt(d, 0, 100, 25, top=100, fmt=g1)
    d.set_ylabel("Electricity (% of supply)")
    yt(e, 0, 400, 100, top=620, fmt=g1)
    e.set_ylabel(f"Annual O$_2$ supply (kt/{YR})")
    inside(
        e,
        [
            P_(PAL["asu"], "Air separation"),
            P_(PAL["h2"], "Electrolysis, direct"),
            P_(O2, "O$_2$ tank, gas"),
            P_(LOX, "O$_2$ tank, liquid"),
        ],
        "upper center",
        2,
        fontsize=6.7,
    )
    for ax in (d, e):
        ax.set_xticks(range(8), xl(ORDER), linespacing=1.15, fontsize=6.4)
        ax.set_xlim(-0.56, 7.56)
    for l, ax, dx in (
        ("a", first["a"], -52.8),
        ("b", first["b"], -34),
        ("c", first["c"], -34),
        ("d", d, -34),
        ("e", e, -34),
    ):
        panel(ax, l, dx=dx, dy=2)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
