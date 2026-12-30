"""Fig. 8. Change in methanol cost for a 40% change of single parameters, and distribution of the cost."""

from matplotlib.colors import LinearSegmentedColormap
from plotlib import *

VC = dict(
    S0="#8A96A3", S0C=PAL["power"], S1="#5BBFE3", S2="#2F6FB7", S3="#23A68A", S4="#F2C14E", S5="#E0533D", S6="#B77BD1"
)
PAR = [
    ("pv", "PV\ninvestment"),
    ("wind", "Wind\ninvestment"),
    ("el", "Electrolyser\ninvestment"),
    ("store", "Storage &\nbattery"),
    ("coal", "Coal\nprice"),
    ("power", "Electricity\nprice"),
    ("carbon", "Carbon\nprice"),
    ("ccs", "CO$_2$ storage\nfee"),
    ("water", "Water\nprice"),
]
SEN = {r["item"]: money(r) for r in table("sensitivity_40pct")}
PCT = {k: money(r) for k, r in table("uncertainty_percentiles", "scenario").items()}
SAM = table("uncertainty_samples")


def cell(z):
    if z < 1e-6:
        return "–"
    if USD:
        return "<0.1" if z < 0.05 else f"{z:.1f}" if z < 9.95 else th(z)
    return "<1" if z < 0.5 else th(z)


def draw():
    fig = plt.figure(figsize=(DOUBLE, 108 * MM))
    a = cont(fig.add_axes([0.115, 0.275, 0.405, 0.675]))
    b = cat(fig.add_axes([0.605, 0.275, 0.380, 0.675]))
    M = np.array([[SEN[p][k] for k in ORDER] for p, _ in PAR])
    cmap = LinearSegmentedColormap.from_list("sens", ["#F4F6F8", "#BFD7EC", "#5E9BD1", "#2F6FB7", "#1C4678"])
    a.imshow(M, cmap=cmap, vmin=0, vmax=M.max(), aspect="auto", interpolation="nearest")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            z = M[i, j]
            a.text(
                j,
                i,
                cell(z),
                ha="center",
                va="center",
                fontsize=FT if z >= 1e-6 else 7.0,
                color=on(cmap(z / M.max())[:3]) if z >= 1e-6 else PAL["grey"],
            )
    a.set_xticks(range(8), xl(ORDER), linespacing=1.15, fontsize=7.0)
    a.set_yticks(range(len(PAR)), [l for _, l in PAR], linespacing=1.0)
    a.tick_params(which="both", length=0, top=False, right=False)
    a.tick_params(axis="x", pad=6.3)
    for y in np.arange(0.5, len(PAR) - 0.5):
        a.axhline(y, color="white", lw=0.8)
    for x in np.arange(0.5, 7.5):
        a.axvline(x, color="white", lw=0.8)
    cb = fig.colorbar(
        plt.cm.ScalarMappable(norm=plt.Normalize(0, M.max()), cmap=cmap),
        cax=fig.add_axes([0.175, 0.112, 0.28, 0.016]),
        orientation="horizontal",
    )
    cb.outline.set_linewidth(0.5)
    cb.ax.tick_params(length=2, width=0.5, labelsize=7.0, direction="in")
    cb.ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda z, _: th(z)))
    cb.set_label(f"Change in methanol cost for a 40% change (± {CUR}/t)", fontsize=7.6, labelpad=2)
    s0 = [PCT["S0"][k] for k in ("p5", "p95")]
    b.axhspan(*s0, fc="#ECEFF2", alpha=0.8, zorder=0)
    for y in s0:
        b.axhline(y, color=PAL["grey"], lw=0.5, ls=(0, (3, 2)), zorder=1)
    for i, k in enumerate(ORDER):
        x = np.array([r[k] for r in SAM]) * K_
        p = PCT[k]
        yy = np.linspace(x.min(), x.max(), 200)
        h, ed = np.histogram(x, bins=45, density=True)
        dn = np.interp(yy, (ed[:-1] + ed[1:]) / 2, np.convolve(h, np.ones(7) / 7, mode="same"))
        b.fill_betweenx(yy, i + 0.06, i + 0.06 + 0.38 * dn / dn.max(), color=VC[k], alpha=0.85, lw=0, zorder=2)
        b.plot([i - 0.08] * 2, [p["p5"], p["p95"]], color=INK, lw=0.7, zorder=3)
        b.add_patch(
            plt.Rectangle((i - 0.16, p["p25"]), 0.16, p["p75"] - p["p25"], fc="white", ec=INK, lw=0.7, zorder=4)
        )
        b.plot([i - 0.16, i], [p["p50"]] * 2, color=INK, lw=1.0, solid_capstyle="butt", zorder=5)
        b.text(i + 0.03, p["p95"] + 22 * K_, th(p["p50"]), ha="right", va="bottom", fontsize=7.0)
    b.set_xticks(range(8), xl(ORDER), linespacing=1.15, fontsize=7.0)
    b.set_xlim(-0.90, 7.56)
    b.set_ylabel(TCOST)
    yt(b, *C((1600, 4800, 800), (300, 600, 100)), bot=1600 * K_, top=4800 * K_)
    b.legend(
        handles=[
            (Patch(fc="white", ec=INK, lw=0.7), Line2D([], [], color=INK, lw=1.0, solid_capstyle="butt")),
            Line2D([], [], color=INK, lw=0.7),
        ],
        labels=["25%–75%, median", "5%–95%"],
        handler_map={tuple: HandlerTuple(ndivide=1, pad=0)},
        loc="upper left",
        fontsize=7.1,
    )
    panel(a, "a", dx=-58)
    panel(b, "b", dx=-38)
    return fig


if __name__ == "__main__":
    apply()
    save(draw(), Path(__file__).stem)
