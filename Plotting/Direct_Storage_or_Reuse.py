"""Direct storage of the remaining CO2 compared with reuse followed by storage."""

from plotlib import *

Z = {k: money(r, "LCOM") for k, r in table("scenarios", "scenario").items()}
CB = {k: money(r) for k, r in table("cost_breakdown", "case").items()}
FEE = money(table("storage_fee")[0])


def draw():
    base = FEE["base"]
    top = 2400 * K_
    fee = np.linspace(0, top, 241)
    st = {k: Z[k]["stored"] / 1000 for k in ("S0C", "S5", "S6")}
    H, PANEL = 80.0, 56.0  # height of the figure and of its panels, mm
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cont(fig.add_axes([XL2, v(16), W2, v(PANEL)]))
    b = cat(fig.add_axes([0.715, v(16), XR2 + W2 - 0.715, v(PANEL)]))
    sty = dict(
        S5=dict(color=INK, lw=1.3), S6=dict(color=PAL["mode_hourly"], lw=1.6), S0C=dict(color=PAL["power"], lw=1.4)
    )
    cost = lambda k, x: Z[k]["LCOM"] + (x - base) * st[k]
    for k in ("S0C", "S5", "S6"):
        a.plot(fee, cost(k, fee), zorder=3.5, **sty[k])
        a.plot([base], [Z[k]["LCOM"]], marker="o", ms=3.4, mfc="white", mec=INK, mew=0.9, ls="none", zorder=6)
        a.text(
            base + 28 * K_,
            Z[k]["LCOM"] + (45 if k == "S6" else -40) * K_,
            th(Z[k]["LCOM"]),
            ha="left",
            va="bottom" if k == "S6" else "top",
            fontsize=6.4,
            path_effects=[pe.withStroke(linewidth=1.6, foreground="white")],
            zorder=5,
        )
    for be, dx, ha in ((FEE["equal_S6_S0C"], 35 * K_, "left"), (FEE["equal_S5_S6"], 0, "center")):
        y = cost("S6", be)
        low = y - 4.1 / 72 * 25.4 * 3400 * K_ / PANEL  # outer circle
        a.plot([be] * 2, [low, 2400 * K_], color=INK, lw=0.6, ls=(0, (3, 2)), zorder=3)
        ring2(a, be, y)
        a.text(
            be + dx,
            y - 130 * K_ if ha == "left" else y + 75 * K_,
            th(be),
            ha=ha,
            va="top" if ha == "left" else "bottom",
            fontsize=FK,
        )
    xt = C([0, round(base), 600, 1200, 1800, 2400], [0, round(base), 100, 200, 300])
    a.axvline(base, color=MUTED, lw=0.6, ls=":", zorder=1)
    a.set_xlim(0, top)
    a.set_xticks(xt, [f"{x}" for x in xt])
    yt(a, *C((2500, 5500, 500), (400, 800, 100)), bot=2400 * K_, top=5800 * K_)
    a.tick_params(axis="x", pad=6.3)
    a.set_ylabel(TCOST)
    a.set_xlabel(f"CO$_2$ purification, transport, and storage fee ({CUR}/t CO$_2$)")
    a.legend(
        handles=[
            Line2D([], [], label=l, **sty[k])
            for k, l in (("S0C", "S0+CCS"), ("S5", "S5, direct storage"), ("S6", "S6, storage after reuse"))
        ],
        loc="upper left",
        bbox_to_anchor=(0.115, 1.0),
        fontsize=7.2,
        handlelength=1.8,
    )
    d = {k: CB["S6"][k] - CB["S5"][k] for k, _, _ in C8}
    rows = sorted([k for k in C8 if abs(d[k[0]]) >= 0.5 * K_], key=lambda k: -d[k[0]])
    n = len(rows)
    f = (lambda z: f"{z:+.1f}".replace("-", "−")) if USD else sg
    net = Z["S6"]["LCOM"] - Z["S5"]["LCOM"] if USD else round(Z["S6"]["LCOM"]) - round(Z["S5"]["LCOM"])
    b.axvline(0, color=INK, lw=0.6, zorder=4)
    g = 3 * K_
    for i, (k, l, cc) in enumerate(rows):
        b.barh(n - i, d[k], 0.62, color=cc, edgecolor="white", linewidth=0.6, zorder=3)
        b.text(
            d[k] + (g if d[k] > 0 else -g), n - i, f(d[k]), ha="left" if d[k] > 0 else "right", va="center", fontsize=FT
        )
    fig._barh = (b,)
    b.barh(0, net, 0.62, facecolor="white", edgecolor=INK, linewidth=0.9, zorder=3, gid="outline")
    b.text(net + g, 0, f(net), ha="left", va="center", fontsize=FK, fontweight="bold")
    b.set_yticks(range(n, -1, -1), [l for _, l, _ in rows] + ["Net"], fontsize=7.4)
    b.tick_params(axis="y", length=0)
    b.set_ylim(-0.6, n + 0.6)
    b.set_xlim(C(-50, -8.6), C(160, 23.6))
    b.set_xticks(C([-50, 0, 50, 100, 150], [-5, 0, 5, 10, 15, 20]))
    b.tick_params(axis="x", direction="in", top=True, pad=6.3)
    b.set_xlabel(f"Cost of S6 minus S5 ({CUR}/t)")
    panel(a, "a", dx=-34)
    panel(b, "b", dx=-112)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
