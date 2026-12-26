"""S3 without air separation compared with a unit kept in part."""

from plotlib import *

R = [
    money(r, "LCOM", "change", "re", "bat", "o2store", "lox", "ln2", "asu_om", "h2") for r in table("air_separation_S3")
]
VG, VL = 0.0533, 1 / 1141  # 10^3 m3 per t: oxygen gas at 1.6 MPa with 10% cushion gas, liquid oxygen
LQD = dict(facecolor=LOX, edgecolor="white", linewidth=0.6)
FULL, OUTL = dict(facecolor="#E7A3BB", edgecolor="white", linewidth=0.6), dict(
    facecolor="#9C2F58", edgecolor="white", linewidth=0.6
)
RED = "#D3202A"
SP = [
    ("re", "Wind & PV", PAL["re"]),
    ("bat", "Battery", PAL["bat"]),
    ("h2", "Electrolysis & H$_2$ storage", PAL["h2"]),
    ("o2store", "O$_2$ gas tank & booster", PAL["o2"]),
    ("lox", "O$_2$ liquefier & liquid tank", LOX),
    ("ln2", "Purchased liquid N$_2$", PAL["power"]),
    ("asu_om", "ASU fixed maintenance", PAL["asu"]),
]


def draw():
    H = 92.8
    fig = plt.figure(figsize=(DOUBLE, H * MM))
    a, b = (cat(fig.add_axes([x, 25.5 / H, 0.405, 62.0 / H])) for x in (0.080, 0.588))
    w = 0.50
    ex = [r["change"] for r in R]
    best = min(range(1, 8), key=lambda i: ex[i])
    LAB = ["0\nG+L", "0\nG"] + [
        f"{r['asu']:.1f}" if r["option"].startswith(("part, lowest", "all")) else f"{r['asu']:.0f}" for r in R[2:]
    ]
    diff = lambda r: f"{r['LCOM'] - R[0]['LCOM']:+.1f}" if USD else sg(round(r["LCOM"]) - round(R[0]["LCOM"]))
    a.axhline(0, color=INK, lw=0.7, zorder=4)
    for i, r in enumerate(R):
        pos, _ = bars(a, i, {k: r[k] for k, _, _ in SP if abs(r[k]) >= 0.3 * K_}, SP, width=w)
        if i == 0:
            a.text(i, -9 * K_, "S3", ha="center", va="top", fontsize=FK, fontweight="bold")
            continue
        a.text(
            i,
            max(pos, ex[i]) + (4.5 if i == best else 5) * K_,
            diff(r),
            ha="center",
            va="bottom",
            fontsize=FK + (0.8 if i == best else 0),
            fontweight="bold" if i == best else "normal",
            color=RED if i == best else INK,
            zorder=9,
        )
    a.plot(
        range(8),
        ex,
        color=INK,
        lw=1.3,
        zorder=6,
        path_effects=[pe.Stroke(linewidth=2.3, foreground="white"), pe.Normal()],
    )
    a.plot(range(8), ex, ls="none", marker="o", ms=4.8, mfc="white", mec=INK, mew=1.1, zorder=7)
    a.plot([best], [ex[best]], ls="none", marker="*", ms=14.5, mfc=RED, mec="white", mew=0.9, zorder=8)
    for i, r in enumerate(R):
        y, z = r["o2tank"] * VG, r["lox_X"] * VL
        b.bar(i, y, w, zorder=3, **(FULL if r["asu"] > 0.5 else OUTL))
        if z:
            b.bar(i, z, w, bottom=y, zorder=3, **LQD)
        b.text(i, y + z + 3.5, f"{y:.0f}+{z:.0f}" if z else f"{y:.0f}", ha="center", va="bottom", fontsize=FK)
    yt(a, *C((-50, 150, 50), (-6, 18, 6)), bot=-62 * K_, top=162 * K_)
    yt(b, 0, 240, 60, top=284)
    for ax in (a, b):
        ax.set_xticks(range(8), LAB, linespacing=1.05)
        ax.set_xlim(-0.56, 7.56)
        ax.set_xlabel("ASU capacity in service, S3 (t/h)", labelpad=1.0)
    a.set_ylabel(f"Cost change against S3 ({CUR}/t)")
    b.set_ylabel("O$_2$ tank volume (10$^3$ m$^3$)")
    inside(
        b,
        [Patch(label="With ASU, gas", **FULL), Patch(label="Without ASU, gas", **OUTL), Patch(label="Liquid", **LQD)],
        "upper right",
        3,
    )
    for t, y, va in (("Added", C(8, 5), "bottom"), ("Reduced", C(-8, -5), "top")):
        a.text(-0.365, y * K_, t, rotation=90, ha="center", va=va, fontsize=FN, color=MUTED)
    for ax, l in ((a, "a"), (b, "b")):
        panel(ax, l, dx=-36)
    ln = [
        Line2D(
            [], [], color=INK, lw=1.3, marker="o", ms=4.8, mfc="white", mec=INK, mew=1.1, label="Change in total cost"
        ),
        Line2D(
            [], [], ls="none", marker="*", ms=11, mfc=RED, mec="white", mew=0.7, label="Lowest cost without liquid tank"
        ),
    ]
    centred(fig, patches(SP) + ln, 4, 12.2 / H, x=0.505, columnspacing=1.2)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
