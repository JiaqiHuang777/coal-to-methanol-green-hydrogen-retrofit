"""Fig. 6. Energy, emissions, and water per year and per tonne, and a comparison of six indicators."""

from plotlib import *

Z, EL, WA = table("scenarios", "scenario"), table("electricity", "scenario"), table("water", "scenario")
C_CC, YEL = "#1F4E9E", "#F2C14E"
WAT = [
    ("process", "Process water", PAL["coal"]),
    ("electrolysis", "Electrolysis water", PAL["h2"]),
    ("c_gas", "Cooling: gas cooling, Rectisol", "#A9CDE8"),
    ("c_syn", "Cooling: synthesis, distillation", PAL["wind"]),
    ("c_cap", "Cooling: CO$_2$ capture", PAL["ccs"]),
]
WET = ("electrolyser_wet", "Cooling: electrolyser (water)", "#8FD3C1")
ELE = [
    ("use_plant", "Process units", PAL["coal"]),
    ("use_asu", "Air separation", ASU),
    ("use_ccs", "CO$_2$ capture", PAL["ccs"]),
    ("use_el", "Electrolysis & H$_2$/O$_2$ compression", PAL["h2"]),
]
EN = [("coal", "Coal", PAL["coal"]), ("elec", "Electricity", YEL)]
CI2 = [("direct", "Direct process emissions", PAL["coal"]), ("power", "Purchased electricity", PAL["power"])]
DOT = dict(marker="D", ms=4.4, mfc="white", mec=ACC, mew=1.2, ls="none", zorder=7)
DH = lambda l: Line2D([], [], label=l, **dict(DOT, ms=4.0))


def bars5(ax, x, val, spec, width, inner=None, fmt=th, fs=6.4):
    y = 0.0
    for k, _, c in spec:
        h = val.get(k) or 0.0
        if h <= 1e-9:
            continue
        ax.bar(x, h, width, bottom=y, color=c, edgecolor="white", linewidth=0.5, zorder=3)
        if inner is not None and h >= inner:
            ax.text(x, y + h / 2, fmt(h), ha="center", va="center", fontsize=fs, color=on(c), zorder=4)
        y += h
    return y


def dots(ax, ys, hi, step, label, fmt, place, fs=6.0):
    ax.tick_params(axis="y", right=False, which="both")
    r = ax.twinx()
    xs = np.arange(len(ys), dtype=float)
    ys = np.asarray(ys, float)
    low = ys < 0.02 * hi
    ring(r.plot(xs[~low], ys[~low], clip_on=False, **DOT)[0])
    r.plot(xs[low], ys[low], clip_on=False, **DOT)
    r.set_ylim(0, hi)
    r.set_yticks(np.arange(0, hi * 0.999, step))
    r.yaxis.set_major_formatter(plt.FuncFormatter(lambda z, _: g1(z)))
    r.spines["right"].set_color(ACC)
    r.spines["right"].set_linewidth(0.85)
    r.tick_params(axis="y", colors=ACC, direction="in", labelsize=7.0)
    r.set_ylabel(label, fontsize=7.2, color=ACC)
    for i, (x, y) in enumerate(zip(xs, ys)):
        dy, va, col, dx, ha = (*place(i), 0.0, "center")[:5]
        r.text(x + dx, y + dy, fmt(y), ha=ha, va=va, fontsize=fs, fontweight="bold", color=col, zorder=8)
    return r


def draw():
    H = 178.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda q: q / H
    X2, W = (0.076, 0.586), 0.354
    YS, HP = (128.5, 70.5, 12.5), 44.0
    a, b, c, d, e = (cat(fig.add_axes([X2[j % 2], v(YS[j // 2]), W, v(HP)])) for j in range(5))
    f = cont(fig.add_axes([X2[1], v(YS[2]), W, v(HP)]))
    f.set_xticks([])
    f.set_yticks([])
    per = []
    for i, k in enumerate(ORDER):
        z, u, w = Z[k], EL[k], WA[k]
        M = z["M"]
        en = dict(coal=z["coal"] * M * 19.8e3 / 1e9, elec=u["use_total"] * M * 3600 / 1e9)
        t = bars5(a, i, en, EN, 0.62)
        for y, q, co in ((en["coal"] / 2, en["coal"], "white"), (en["coal"] + en["elec"] / 2, en["elec"], INK)):
            if q > 3.0:
                a.text(i, y, f"{q:.1f}", ha="center", va="center", fontsize=6.0, color=co, zorder=4)
        a.text(i, t + 0.55, f"{t:.1f}", ha="center", va="bottom", fontsize=6.8)
        per.append(z["coal"] * 19.8 + 3.6 * u["use_total"])
        t = bars5(b, i, u, ELE, 0.62, inner=0.9, fmt=lambda q: f"{q:.2f}", fs=6.0)
        b.text(i, t + 0.13, f"{t:.2f}", ha="center", va="bottom", fontsize=6.8)
        t = bars5(c, i, dict(direct=z["direct"] * M / 1e3, power=z["power"] * M / 1e3), CI2, 0.62)
        assert abs(t - z["emis_kt"]) < 0.6, k
        c.text(i, t + (45 if t < 50 else 15), f"{t:.0f}", ha="center", va="bottom", fontsize=6.8)
        t = bars5(d, i, {x: y * M / 1e6 for x, y in w.items() if isinstance(y, float)}, WAT, 0.62)
        d.text(i, t + 0.09, f"{t:.2f}", ha="center", va="bottom", fontsize=6.8)
    yt(a, 0, 30, 10, top=48, fmt=g1)
    a.set_ylabel(f"Annual energy input (PJ/{YR})", fontsize=7.4)
    dots(a, per, 50, 15, "Energy use per tonne (GJ/t)", lambda z: f"{z:.1f}", lambda i: (1.9, "bottom", ACC))
    lg = inside(
        a,
        patches(EN) + [DH("Per tonne (right axis)")],
        "upper left",
        3,
        fontsize=6.0,
        columnspacing=0.65,
        handlelength=1.15,
    )
    lg.get_texts()[-1].set_color(ACC)
    yt(b, 0, 6, 2, top=15.2, fmt=g1)
    b.set_ylabel("Electricity use per tonne (MWh/t)", fontsize=7.4)
    b.tick_params(axis="y", right=False, which="both")
    r = b.twinx()
    r.set_ylim(-52, 150)
    r.set_yticks([40, 60, 80, 100])
    r.set_ylabel("Efficiency, conversion (%)", fontsize=7.2, color=INK)
    r.yaxis.set_label_coords(1.105, 0.60)
    r.tick_params(axis="y", colors=INK, direction="in", labelsize=7.0)
    DE, DC = dict(DOT, ms=3.5, mew=1.05), dict(marker="o", ms=3.7, mfc="white", mec=C_CC, mew=1.05, ls="none", zorder=7)
    for ys, st, co in (([Z[k]["eff"] for k in ORDER], DE, ACC), ([Z[k]["carbon_conversion"] for k in ORDER], DC, C_CC)):
        r.plot(range(8), ys, **st)
        [
            r.text(
                i,
                y + (5.2 if y > 50 else -5.2),
                f"{y:.1f}",
                ha="center",
                va="bottom" if y > 50 else "top",
                fontsize=6.0,
                fontweight="bold",
                color=co,
                zorder=8,
            )
            for i, y in enumerate(ys)
        ]
    lg = inside(
        b,
        patches(ELE)
        + [
            Line2D([], [], label="Energy efficiency (right axis)", **DE),
            Line2D([], [], label="Carbon conversion (right axis)", **DC),
        ],
        "upper left",
        2,
        fontsize=6.0,
        columnspacing=0.7,
        handlelength=1.1,
    )
    [t.set_color(co) for t, co in zip(lg.get_texts()[-2:], (ACC, C_CC))]
    yt(c, 0, 900, 300, top=1040, fmt=g1)
    c.set_ylabel(f"Annual emissions (kt CO$_2$e/{YR})", fontsize=7.4)
    dots(
        c,
        [Z[k]["CI"] for k in ORDER],
        3.12,
        1,
        TCI,
        lambda z: f"{z:.3f}",
        lambda i: (
            (-0.18, "top", "white") if i < 3 else ((0.122, "bottom", "white") if i < 6 else (0.43, "bottom", ACC))
        ),
        fs=5.0,
    )
    lg = inside(c, patches(CI2) + [DH("Per tonne (right axis)")], "upper right", 1, fontsize=6.0, columnspacing=0.7)
    lg.set_bbox_to_anchor((0.978, 1.0), transform=c.transAxes)
    lg.get_texts()[-1].set_color(ACC)
    yt(d, 0, 4, 1, top=7.7, fmt=g1)
    d.set_ylabel(f"Annual fresh water (Mt/{YR})", fontsize=7.4)
    dr = dots(
        d,
        [WA[k]["total"] for k in ORDER],
        12.87,
        2,
        "Fresh water per tonne (t/t)",
        lambda z: f"{z:.2f}",
        lambda i: (0.42, "bottom", ACC) if i < 3 else (-0.68, "top", "white"),
    )
    dr.yaxis.set_label_coords(1.105, 0.5)
    lg = inside(
        d,
        patches(WAT) + [DH("Per tonne (right axis)")],
        "upper left",
        2,
        fontsize=5.8,
        columnspacing=0.7,
        handlelength=1.1,
    )
    lg.get_texts()[-1].set_color(ACC)
    s0 = WA["S0"]["total"]
    cap = [s0 * Z["S0"]["M"] / 1e3 / WA[k]["total"] for k in ORDER]
    for i, k in enumerate(ORDER):
        if k in ("S0", "S0C", "S1"):
            t = bars5(e, i, WA[k], WAT, 0.52)
            e.bar(i, t, 0.49, color="white", lw=0, zorder=2.5)
            e.text(i, t + 0.16, f"{t:.2f}", ha="center", va="bottom", fontsize=5.6)
        else:
            t, u = bars5(e, i - 0.225, WA[k], WAT, 0.335), bars5(e, i + 0.225, WA[k], WAT + [WET], 0.335)
            e.text(i - 0.225, t + 0.24, f"{t:.2f}", ha="center", va="baseline", fontsize=5.6)
            e.text(i + 0.225, u + 0.14, f"{u:.2f}", ha="center", va="bottom", fontsize=5.6, color="#2D6A5B")
    e.axhline(s0, color=INK, lw=0.7, ls=(0, (3.5, 2)), zorder=2)
    yt(e, 0, 10, 2.5, top=26.6, fmt=g1)
    e.set_ylabel("Fresh water (t/t)", fontsize=7.4)
    er = dots(
        e,
        cap,
        715.0,
        150,
        f"Output at S0 water (kt/{YR})",
        lambda z: f"{z:.0f}",
        lambda i: (0.0, "center", ACC, 0.24, "left") if i == 1 else (24.0, "bottom", ACC),
    )
    er.axhline(Z["S0"]["M"] / 1e3, color=ACC, lw=0.55, ls=(0, (2.2, 2.0)), zorder=2)
    er.set_yticks([0, 150, 300, 450])
    lg = inside(
        e,
        patches(WAT + [WET]) + [DH("Output at S0 water (right axis)")],
        "upper left",
        2,
        fontsize=5.8,
        columnspacing=0.7,
        handlelength=1.1,
    )
    lg.get_texts()[-1].set_color(ACC)
    for ax in (a, b, c, d, e):
        ax.set_xticks(range(8), xl(ORDER), fontsize=6.0, linespacing=1.15)
        ax.set_xlim(-0.58, 7.58)
    p = fig.add_axes([X2[1] + 0.036, v(YS[2] + 9.4), W - 0.072, v(28.6)], polar=True)
    p.set_facecolor("none")
    names = [
        "CO$_2$ abatement",
        "Methanol\noutput",
        "Water\nsaving",
        "Carbon conversion",
        "Energy\nefficiency",
        "Cost\nadvantage",
    ]
    picks = [
        ("S0", "S0 Ref", "#52606D", (0, (3, 1.5)), 0.07),
        ("S0C", "S0+CCS", PAL["power"], "-", 0.11),
        ("S3", "S3=S2+O$_2$", PAL["h2"], "-", 0.12),
        ("S6", "S6=S4+CCS", PAL["wind"], "-", 0.14),
    ]
    score = lambda z, w: [
        z["cut"],
        100 * (z["M"] / 1e4 - 30) / 42.0,
        100 * (9.2 - w["total"]) / 3.4,
        z["carbon_conversion"],
        100 * (z["eff"] - 50.0) / 8.0,
        100 * (4100 - z["LCOM"]) / 1700.0,
    ]
    ang = list(np.linspace(0, 2 * np.pi, 6, endpoint=False))
    ang += ang[:1]
    p.set_theta_offset(np.pi / 2)
    p.set_theta_direction(-1)
    p.set_ylim(0, 100)
    p.set_yticks([25, 50, 75])
    p.set_yticklabels([""] * 3)
    [
        p.text(np.radians(30), q, t, ha="left", va="center", fontsize=5.6, color="#7A8694", zorder=6)
        for q, t in ((57, "50"), (107, "100"))
    ]
    p.grid(color="#DCE1E7", linewidth=0.55)
    p.spines["polar"].set_color("#C5CED6")
    p.spines["polar"].set_linewidth(0.65)
    for k, _, co, ls, al in picks:
        s = score(Z[k], WA[k])
        s += s[:1]
        p.plot(ang, s, color=co, lw=1.4, ls=ls, zorder=4, clip_on=False)
        p.fill(ang, s, color=co, alpha=al, zorder=2)
        p.scatter(ang[:-1], s[:-1], s=13, facecolor="white", edgecolor=co, linewidth=1.0, zorder=5, clip_on=False)
    p.set_xticks(ang[:-1])
    p.set_xticklabels([""] * 6)
    for t, l in zip(ang[:-1], names):
        g = round(np.degrees(t)) % 360
        ha, va, rr = (
            ("center", "bottom", 105.7)
            if g == 0
            else (
                ("center", "top", 104.7)
                if g == 180
                else (("left", "center", 108.5) if g < 180 else ("right", "center", 108.5))
            )
        )
        p.text(t, rr, l, ha=ha, va=va, fontsize=6.0, color=INK, linespacing=1.0)
    f.legend(
        handles=[
            Line2D([], [], color=co, lw=1.4, ls=ls, marker="o", ms=3.3, mfc="white", mec=co, mew=1.0, label=n)
            for _, n, co, ls, _ in picks
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.008),
        ncol=2,
        frameon=False,
        fontsize=6.0,
        handlelength=2.6,
        columnspacing=0.9,
        labelspacing=0.2,
    )
    for ax, l in zip((a, b, c, d, e, f), "abcdef"):
        panel(ax, l, dx=-34, dy=2)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
