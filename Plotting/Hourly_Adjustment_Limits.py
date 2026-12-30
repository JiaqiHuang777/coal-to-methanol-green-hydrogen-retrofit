"""Fig. S7. Hourly adjustment of the coal-to-hydrogen ratio at different limits of the carbon intensity."""

from si_common import *


def draw():
    H = 93.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a, b, c = (cat(fig.add_axes([x, v(21), W3, v(66)])) for x in X3)
    K = [
        ("1.50", "cicap_150"),
        ("1.25", "cicap_125"),
        ("1.00", "cicap_100"),
        ("0.75", "cicap_075"),
        ("0.50", "cicap_050"),
        ("S2", "S2"),
    ]
    mid = offset_copy(c.transData, fig=fig, x=0.65, y=0, units="points")
    for i, (_, k) in enumerate(K):
        e = X[k]
        top, _ = bars(a, i, e, CLS, width=0.66)
        a.text(i, top + 45 * K_, th(e["LCOM"]), ha="center", va="bottom", fontsize=7.0)
        b.bar(i, e["tank"], 0.62, color=PAL["store"], edgecolor="white", linewidth=0.6, zorder=3)
        b.text(i, e["tank"] + 14, th(e["tank"]), ha="center", va="bottom", fontsize=7.0)
        top, _ = bars(c, i - 0.2, e, [("W", "", PAL["wind"]), ("PV", "", PAL["pv"])], width=0.38)
        c.text(i - 0.2, top + 40, th(top), ha="center", va="bottom", fontsize=7.0, rotation=90, transform=mid)
        c.bar(i + 0.2, e["E"], 0.38, color=PAL["h2"], edgecolor="white", linewidth=0.6, zorder=3)
        c.text(i + 0.2, e["E"] + 40, th(e["E"]), ha="center", va="bottom", fontsize=7.0, rotation=90, transform=mid)
    yt(a, 0, *C((4000, 1000), (600, 150)), top=4300 * K_)
    a.set_ylabel(TCOST)
    yt(b, 0, 1200, 300, top=1360)
    b.set_ylabel("H$_2$ storage, working gas (t)")
    yt(c, 0, 3000, 1000, top=3700)
    c.set_ylabel("Installed capacity (MW)")
    for ax in (a, b, c):
        ax.set_xticks(range(6), [l for l, _ in K])
        ax.set_xlim(-0.6, 5.6)
        ax.set_xlabel(TCAP)
    inside(c, [P_(PAL["wind"], "Wind"), P_(PAL["pv"], "PV"), P_(PAL["h2"], "Electrolyser")], "upper left", 1)
    centred(fig, patches(C6), 6, v(7.0), columnspacing=1.2)
    for ax, l in ((a, "a"), (b, "b"), (c, "c")):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
