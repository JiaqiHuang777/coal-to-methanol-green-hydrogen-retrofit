"""Adjustment modes at different limits of the carbon intensity."""

from si_common import *


def draw():
    H = 132.0
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    v = lambda y: y / H
    a = cat(fig.add_axes([0.072, v(87), 0.916, v(39)]))
    b = cat(fig.add_axes([0.072, v(20), 0.33, v(43)]))
    c = cat(fig.add_axes([0.489, v(20), 0.499, v(43)]))
    xs, labs = [], []
    BLUE = ["#A9CDE8", "#5E9BD1", "#1C4678"]
    for i, (cl, cp) in enumerate((("1.40", "140"), ("1.35", "135"))):
        for j, (l, m) in enumerate(
            (("At limit", "lvfix"), ("Fixed", "lvc"), ("Weekly + ramp", "lvwr"), ("Hourly", "lv"))
        ):
            e = X[m if m == "lvfix" else f"{m}_{cp}"]
            x = i * 5 + j
            xs.append(x)
            labs.append(l)
            top, _ = bars(a, x, e, CLS, width=0.72, inner=330 * K_, fs=6.6)
            a.text(x, top + 45 * K_, th(e["LCOM"]), ha="center", va="bottom", fontsize=7.0)
            b.bar(x, e["tank"], 0.72, color=PAL["store"], edgecolor="white", linewidth=0.6, zorder=3)
            b.text(x, e["tank"] + 4, th(e["tank"]), ha="center", va="bottom", fontsize=7.0)
        a.text(i * 5 + 1.5, -0.158, cl, transform=a.get_xaxis_transform(), ha="center", va="top", fontsize=7.4)
        b.text(i * 5 + 1.5, -0.262, cl, transform=b.get_xaxis_transform(), ha="center", va="top", fontsize=7.4)
    a.set_xticks(xs, labs, fontsize=6.8)
    b.set_xticks(xs, [l.replace(" + ", "\n+ ") for l in labs], rotation=90, fontsize=6.8, linespacing=1.0)
    a.set_xlabel(TCAP, labelpad=11.5)
    b.set_xlabel(TCAP, labelpad=14)
    for ax in (a, b):
        ax.set_xlim(-0.7, 8.7)
    yt(a, 0, *C((3000, 1000), (450, 150)), top=3700 * K_)
    a.set_ylabel(TCOST)
    yt(b, 0, 300, 60, top=330)
    b.set_ylabel("H$_2$ storage, working gas (t)")
    centred(fig, patches(C6), 6, v(73.2), columnspacing=1.2)
    T = [
        ("Ramp\n5%/h", "flexr5"),
        ("Ramp\n2%/h", "flexr2"),
        ("Ramp\n0.5%/h", "flexq005"),
        ("Daily\n ", "flexd"),
        ("Daily\n+ ramp", "flexdr"),
        ("Weekly\n ", "flexw"),
        ("Weekly\n+ ramp", "flexwr"),
    ]
    for i, (_, m) in enumerate(T):
        have = [(j, cp) for j, cp in enumerate(("125", "100", "075")) if f"{m}_{cp}" in X]
        n = len(have)
        for k, (j, cp) in enumerate(have):
            z = (
                X[f"{m}_{cp}"]["LCOM"] - X[f"cicap_{cp}"]["LCOM"]
                if USD
                else round(X[f"{m}_{cp}"]["LCOM"]) - round(X[f"cicap_{cp}"]["LCOM"])
            )
            x = i + (k - (n - 1) / 2) * 0.28
            c.bar(x, z, 0.26, color=BLUE[j], edgecolor="white", linewidth=0.5, zorder=3)
            c.text(x, z + 1.5 * K_, f"{abs(z):.1f}" if USD else th(abs(z)), ha="center", va="bottom", fontsize=7.0)
    c.set_xticks(range(len(T)), [l for l, _ in T], fontsize=6.8, linespacing=1.1)
    c.set_xlim(-0.6, len(T) - 0.4)
    yt(c, 0, *C((90, 30), (12, 4)), top=150 * K_)
    c.set_ylabel(f"Extra cost relative to\nhourly adjustment ({CUR}/t)", linespacing=1.2)
    inside(c, [P_(co, f"Limit {l} t CO$_2$e/t") for co, l in zip(BLUE, ("1.25", "1.00", "0.75"))], "upper left", 1)
    for ax, l in ((a, "a"), (b, "b"), (c, "c")):
        panel(ax, l, dx=-34)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
