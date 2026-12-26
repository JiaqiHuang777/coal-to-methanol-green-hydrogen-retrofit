"""Methanol output, cost, carbon intensity, average abatement cost, and cost against the carbon price."""

from plotlib import *

Z = {k: money(r, "LCOM", "LCOM0", "AC", "pc_vs_S0C") for k, r in table("scenarios", "scenario").items()}
CB = {k: money(r) for k, r in table("cost_breakdown", "case").items()}


def draw():
    H = 219.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    fig._lim = 1.9
    a, b, c, d = (cat(fig.add_axes([X, v(y), W2, v(h)])) for y, h in ((155, 58), (84, 58)) for X in (XL2, XR2))
    s0 = Z["S0"]
    nc = [x for x in C8 if x[0] != "carbon"]
    ci0 = s0["CI"]
    ref = dict(color=INK, lw=0.95, ls=(0, (2.8, 1.5)), zorder=2)
    a.axhline(s0["M"] / 1e3, **ref)
    b.axhline(s0["LCOM"], **ref)
    c.axhline(ci0, **ref)
    d.axhline(0, color=INK, lw=0.7, zorder=4)
    for i, k in enumerate(ORDER):
        m = Z[k]["M"] / 1e3
        a.bar(i, m, 0.66, color=PAL["wind"], edgecolor="white", linewidth=0.6, zorder=3)
        a.text(i, m + 11, f"{m:.0f}", ha="center", va="bottom", fontsize=FK)
        if m > 360:
            a.text(
                i,
                m + 63,
                f"+{100 * (Z[k]['M'] / s0['M'] - 1):.0f}%",
                ha="center",
                va="bottom",
                fontsize=6.2,
                color=MUTED,
            )
        top, _ = bars(b, i, CB[k], C8, width=0.66, inner=520 * K_, fs=6.1)
        b.text(i, top + 45 * K_, th(Z[k]["LCOM"]), ha="center", va="bottom", fontsize=FK)
        ci = Z[k]["CI"]
        top, _ = bars(
            c,
            i,
            dict(direct=Z[k]["direct"], power=Z[k]["power"]),
            [("direct", "", PAL["coal"]), ("power", "", PAL["power"])],
            width=0.66,
            inner=0.19 if k in ("S0", "S0C") else None,
            fmt=lambda z: f"{z:.2f}",
        )
        c.text(i, top + 0.04, f"{ci:.3f}", ha="center", va="bottom", fontsize=7.0)
        if k != "S0":
            c.text(i, ci0 - 0.055, f"−{100 * (1 - ci / ci0):.1f}%", ha="center", va="top", fontsize=6.2, color=MUTED)
            c.annotate("", xy=(i, top + 0.22), xytext=(i, ci0 - 0.20), arrowprops=dict(ARW, lw=0.75), zorder=5)
    for i, k in enumerate(ORDER[1:]):
        dc = ci0 - Z[k]["CI"]
        parts = {x: (CB[k][x] - CB["S0"][x]) / dc for x, _, _ in nc}
        t = Z[k]["AC"]
        assert abs(sum(parts.values()) - t) < 0.5, k
        pos, _ = bars(d, i, parts, nc, width=0.56)
        ring(d.plot([i], [t], **DIA)[0])
        d.text(i, max(pos + 45 * K_, t + 100 * K_), th(t), ha="center", va="bottom", fontsize=FK)
    yt(a, 0, 800, 200, top=860)
    a.set_ylabel(f"Methanol output (kt/{YR})")
    yt(b, 0, *C((4000, 1000), (600, 150)), top=4500 * K_)
    b.set_ylabel(TCOST)
    yt(c, 0, 3, 1, top=3.35, fmt=g1)
    c.set_ylabel(TCI)
    inside(
        c, [P_(PAL["coal"], "Direct process emissions"), P_(PAL["power"], "Purchased electricity")], "upper right", 2
    )
    yt(d, *C((-500, 1500, 500), (-80, 240, 80)), bot=-750 * K_, top=1850 * K_)
    d.set_ylabel(f"Average abatement cost\nrelative to S0 ({CUR}/t CO$_2$e)", linespacing=1.2, labelpad=2.0)
    for ax, ks in ((a, ORDER), (b, ORDER), (c, ORDER), (d, ORDER[1:])):
        ax.set_xticks(range(len(ks)), xl(ks), linespacing=1.15, fontsize=7.0)
        ax.set_xlim(-0.56, len(ks) - 0.44)
    pc = np.array([0.0, 1200.0 * K_])
    ks = ORDER[1:]
    gx = 0.016
    w_ = (0.90 - 6 * gx) / 7
    row = []
    cc = PAL["power"]
    DS, DC = (0, (2.8, 1.5)), (0, (1.6, 1.2))
    line = lambda k: Z[k]["LCOM0"] + pc * Z[k]["CI"]
    for n, k in enumerate(ks):
        ax = cont(fig.add_axes([XL2 + n * (w_ + gx), v(29.5), w_, v(37)]))
        row.append(ax)
        B = [(np.full(2, CB[k][x]), co) for x, _, co in nc if CB[k][x] > 0.5 * K_] + [(pc * Z[k]["CI"], PAL["carbon"])]
        Y = np.cumsum([y for y, _ in B], axis=0)
        t = [max(y) for y, _ in B]
        for y, (_, co) in zip(Y[::-1], B[::-1]):
            ax.fill_between(pc, 0, y, color=co, lw=0, zorder=2)
        for j in range(len(B) - 1):
            if min(t[j], t[j + 1]) >= 75.0 * K_:
                ax.plot(pc, Y[j], color="white", lw=0.45, zorder=2.1)
        ax.plot(pc, line("S0"), color=INK, lw=0.95, ls=DS, zorder=3.5)
        pts = [(Z[k]["AC"], -4, 3, "right", "bottom")]
        if k in HS:
            ax.plot(pc, line("S0C"), color=cc, lw=0.95, ls=DC, zorder=3.5)
            q = Z[k]["pc_vs_S0C"]
            left = q < 950 * K_
            pts.append((q, 2.5 if left else -2.5, -6, "left" if left else "right", "top"))
        for x, dx, dy, ha, va in pts:
            y = Z[k]["LCOM0"] + x * Z[k]["CI"]
            ax.plot([x, x], [0, y], color=INK, lw=0.55, ls=":", alpha=0.8, zorder=3.4)
            ring2(ax, x, y)
            ax.annotate(
                th(x),
                (x, y),
                xytext=(dx, dy),
                textcoords="offset points",
                ha=ha,
                va=va,
                fontsize=7.0,
                color=INK,
                zorder=7,
            )
        ax.text(
            0.07,
            0.94,
            "S0+CCS" if k == "S0C" else k,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.0,
            fontweight="bold",
        )
        xt = C((0, 500, 1000), (0, 75, 150))
        ax.set_xlim(0, pc[1])
        ax.set_xticks(xt, [f"{x}" for x in xt], fontsize=6.8)
        yy = C((0, 2000, 4000, 6000), (0, 250, 500, 750))
        ax.set_ylim(0, 6000 * K_)
        ax.set_yticks(yy, [th(z) for z in yy] if n == 0 else [""] * 4)
        ax.tick_params(length=2.2)
    e = row[0]
    e.set_ylabel(TCOST)
    fig.text(XL2 + 0.45, v(23.5), f"Carbon price ({CUR}/t CO$_2$)", ha="center", va="top", fontsize=8.4)
    mk = [
        Ln(INK, "S0 (a–c, e)", 0.95, DS),
        Ln(cc, "S0+CCS (e)", 0.95, DC),
        NET("Net value (d)"),
        (
            Line2D([], [], marker="o", ms=7.6, mfc="none", mec=INK, mew=0.55, ls="none"),
            Line2D([], [], marker="o", ms=4.2, mfc="white", mec=INK, mew=0.9, ls="none"),
        ),
    ]
    centred(
        fig,
        patches(C8) + mk,
        5,
        v(14.5),
        fontsize=6.9,
        labels=[h.get_label() for h in patches(C8) + mk[:-1]] + ["Equal cost (e)"],
        handler_map={tuple: HandlerTuple(ndivide=1, pad=0)},
    )
    for ax, l in zip((a, b, c, d, e), "abcde"):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
