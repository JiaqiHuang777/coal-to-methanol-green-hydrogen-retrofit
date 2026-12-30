"""Fig. S9. Change in the cost of S2 for changed settings, and break-even carbon prices of S6."""

from si_common import *

PAR = {k: money(r) for k, r in table("SI_parity", "case").items()}


def draw():
    H = 142.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cat(fig.add_axes([XL2, v(87), XR2 + W2 - XL2, v(48)]))
    b, c = (cat(fig.add_axes([x, v(20), W2, v(45)])) for x in (XL2, XR2))
    d = lambda k: X[k]["LCOM"] - X["S2"]["LCOM"] if USD else round(X[k]["LCOM"]) - round(X["S2"]["LCOM"])
    G = [
        ("Discount rate\n6%/10%", "dr_06", "dr_10"),
        ("Wind & PV\ninvestment\n−20%", "re_080", None),
        (f"Electrolyser\n{C('1224/2500', '170/348')}\n{CUR}/kW", "alk_1224", "alk_2500"),
        ("Wind & PV\nfull-load hours\n±10%", "res_090", "res_110"),
        ("PV full-load\nhours ±10%", "pres_090", "pres_110"),
        ("Wind full-load\nhours ±10%", "wres_090", "wres_110"),
        (f"Coal price\n{C('362/562', '50/78')}\n{CUR}/t", "coal_362", "coal_562"),
        ("Replacement\ncost ratio\n100%", None, "repl_100"),
        ("H$_2$ storage\nefficiency\n99%", "h2loss99", None),
    ]
    a.axhline(0, color=INK, lw=0.65, zorder=4)
    for i, (_, lo, hi) in enumerate(G):
        for j, (k, co) in enumerate(((lo, PAL["wind"]), (hi, PAL["power"]))):
            if k:
                z = d(k)
                x = i + (j - 0.5) * 0.38
                a.bar(x, z, 0.36, color=co, edgecolor="white", linewidth=0.6, zorder=3)
                a.annotate(
                    sg(z),
                    (x, z),
                    xytext=(0, 2.6 if z > 0 else -2.6),
                    textcoords="offset points",
                    ha="center",
                    va="baseline" if z > 0 else "top",
                    fontsize=7.0,
                )
    a.set_xticks(range(len(G)), [g[0] for g in G], fontsize=6.9, linespacing=1.12)
    a.set_xlim(-0.6, len(G) - 0.4)
    yt(a, *C((-400, 400, 200), (-60, 60, 30)), bot=-520 * K_, top=560 * K_)
    a.set_ylabel(f"Change in methanol cost ({CUR}/t)")
    inside(a, [P_(PAL["wind"], "Lower value"), P_(PAL["power"], "Higher value")], "upper right", 2)
    cols = [PAL["coal"], PAL["h2"], PAL["wind"], PAL["ci_re"]]
    for ax, ref, l in ((b, "S0C", "S0+CCS"), (c, "S0", "S0")):
        for i, coal in enumerate(("362", "462", "562")):
            for j, (r, co) in enumerate(zip((0, 10, 20, 30), cols)):
                z = PAR[f"{ref}_{coal}"][f"cut_{r}"]
                x = i + (j - 1.5) * 0.21
                ax.bar(x, max(z, 0.0), 0.20, color=co, edgecolor="white", linewidth=0.5, zorder=3)
                ax.text(x, max(z, 0.0) + 12 * K_, th(z) if z >= 0 else "<0", ha="center", va="bottom", fontsize=7.0)
        ax.set_xticks(range(3), C(["362", "462", "562"], ["50", "64", "78"]))
        ax.set_xlim(-0.56, 2.56)
        ax.set_xlabel(f"Coal price ({CUR}/t)")
        yt(ax, 0, *C((1000, 250), (140, 35)), top=1150 * K_)
        ax.set_ylabel(f"Carbon price at which S6\nequals {l} ({CUR}/t CO$_2$)", linespacing=1.2, labelpad=1.6)
    centred(
        fig,
        [
            P_(co, l)
            for co, l in zip(cols, ("Base investment", "Wind, PV, electrolyser & storage −10%", "−20%", "−30%"))
        ],
        4,
        v(5.5),
    )
    for ax, l in ((a, "a"), (b, "b"), (c, "c")):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
