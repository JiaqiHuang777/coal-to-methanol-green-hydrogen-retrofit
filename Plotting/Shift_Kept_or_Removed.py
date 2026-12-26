"""Water-gas shift kept in part or removed in S2-S6."""

from plotlib import *

SH = {}
CLS = [k for k, _, _ in C8]
for r in table("shift"):
    SH.setdefault(r["scenario"], {})[r["option"]] = money(r, "LCOM", "AC", *CLS)


def draw():
    KEPT, GONE = dict(facecolor="#DDB892", edgecolor="white", linewidth=0.6), dict(
        facecolor="#8A4B2A", edgecolor="white", linewidth=0.6
    )
    H = 128.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cat(fig.add_axes([XL2, v(32), W2, v(88)]))
    b = cat(fig.add_axes([XR2, v(81.5), W2, v(38.5)]))
    c = cat(fig.add_axes([XR2, v(32), W2, v(38.5)]))
    K = [k for k in C8 if k[0] != "power"]
    seen = set()
    a.axhline(0, color=INK, lw=0.6, zorder=4)
    for i, k in enumerate(HS):
        w, r = SH[k]["kept"], SH[k]["removed"]
        parts = {x: r[x] - w[x] for x, _, _ in K if abs(r[x] - w[x]) >= 0.5 * K_}
        net = round(r["LCOM"]) - round(w["LCOM"])
        seen |= {x for x, z in parts.items() if abs(z) >= 3 * K_}
        pos, _ = bars(a, i, parts, K, width=0.60, inner=55 * K_, fmt=lambda z: f"{z:+.0f}")
        for t in a.texts:
            if abs(t.get_position()[0] - i) < 0.01 and abs(t.get_position()[1] - net) < 62 * K_:
                t.set_y(net + 62 * K_)
        ring(a.plot([i], [net], **DIA)[0])
        a.text(i, pos + 12 * K_, f"+{net}", ha="center", va="bottom", fontsize=FK)
        for ax, key in ((b, "CI"), (c, "AC")):
            for j, (sty, z) in enumerate(((KEPT, w), (GONE, r))):
                x = i + (j - 0.5) * 0.43
                ax.bar(x, z[key], 0.38, zorder=3, **sty)
                ax.text(
                    x,
                    z[key] + (0.02 if key == "CI" else 11 * K_),
                    f"{z[key]:.3f}" if key == "CI" else th(z[key]),
                    ha="center",
                    va="bottom",
                    fontsize=6.4 if key == "CI" and k in ("S5", "S6") else 6.8,
                )
    yt(a, *C((-600, 800, 200), (-80, 120, 40)), bot=-770 * K_, top=880 * K_)
    a.set_ylabel(f"Cost change when the shift is removed ({CUR}/t)")
    a.set_xticks(
        range(5),
        [f"{k}\n\u2003\u2009{th(SH[k]['kept']['LCOM'])}\u2009→\n{th(SH[k]['removed']['LCOM'])}" for k in HS],
        linespacing=1.12,
        fontsize=7.4,
    )
    a.set_xlabel(f"Methanol cost, shift kept → removed ({CUR}/t)")
    b.set_xticks(range(5), HS)
    c.set_xticks(range(5), xl(HS), linespacing=1.15)
    for ax in (a, b, c):
        ax.set_xlim(-0.56, 4.56)
    yt(b, 0, 0.8, 0.2, top=1.0, fmt=lambda z: f"{z:.1f}")
    b.set_ylabel("Carbon intensity\n(t CO$_2$e/t)", linespacing=1.2)
    yt(c, 0, *C((600, 200), (90, 30)), top=860 * K_)
    c.set_ylabel(f"Average abatement cost\n({CUR}/t CO$_2$e)", linespacing=1.2)
    for ax, loc in ((b, "upper right"), (c, "upper left")):
        inside(ax, [Patch(label="Partial shift kept", **KEPT), Patch(label="Shift removed", **GONE)], loc, 2)
    for ax, l in ((a, "a"), (b, "b"), (c, "c")):
        panel(ax, l, dx=-34)
    centred(fig, patches([k for k in K if k[0] in seen]) + [NET("Net change")], 5, v(12.0))
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
