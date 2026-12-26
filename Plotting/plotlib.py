"""Shared style, units and data access of the plotting scripts.

python Output_Cost_Emissions.py [--currency CNY|USD] [--data Data] [--output Output] [--dpi 1050]
"""

from __future__ import annotations
import argparse, csv, io, re
from pathlib import Path
import numpy as np
import matplotlib
import matplotlib.font_manager
import matplotlib.legend
import matplotlib.patheffects as pe
import matplotlib.text
from matplotlib.legend_handler import HandlerTuple

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.transforms import offset_copy

DEFAULT_CURRENCY = "CNY"
_p = argparse.ArgumentParser(add_help=True)
_p.add_argument("--currency", choices=("CNY", "USD"), default=DEFAULT_CURRENCY)
_p.add_argument("--data", default=str(Path(__file__).resolve().parent / "Data"))
_p.add_argument("--output", default=str(Path(__file__).resolve().parent / "Output"))
_p.add_argument("--dpi", type=int, default=1050)
ARGS = _p.parse_args()
CUR, RATE = ARGS.currency, 7.18
USD = CUR == "USD"
K_ = 1 / RATE if USD else 1.0
YR = "y" if USD else "a"
DATA, OUT = Path(ARGS.data), Path(ARGS.output)


def C(cny, usd):
    return usd if USD else cny


MM = 1 / 25.4
DOUBLE = 183 * MM
FONTS = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
FONT = next((f for f in ("Arial", "Liberation Sans", "Arimo", "Helvetica") if f in FONTS), "DejaVu Sans")
INK, MUTED = "#1F2933", "#52606D"
PAL = dict(
    base="#D5DAE0",
    coal="#37424D",
    power="#8A4B2A",
    carbon="#F2C14E",
    wind="#2F6FB7",
    pv="#F08A24",
    re="#2F6FB7",
    ci_re="#A9CDE8",
    bat="#B77BD1",
    h2="#23A68A",
    store="#B5446E",
    ccs="#E0533D",
    asu="#A9B4BF",
    o2="#F08A24",
    mode_fixed="#8A4B2A",
    mode_weekly="#E0533D",
    mode_hourly="#5BBFE3",
    curt="#DCE1E7",
    grey="#8A96A3",
)
SHIFT, ASU, O2, LOX, SYN, RECT, ACC = "#F7B267", PAL["asu"], "#B8D432", "#7CC3DC", PAL["power"], PAL["ci_re"], "#8E0F1D"
FK, FT, FI, FN = 7.8, 7.4, 6.7, 7.2
ORDER = ["S0", "S0C", "S1", "S2", "S3", "S4", "S5", "S6"]
HS = ORDER[3:]
L6 = ORDER[2:]
SUB = {"S0": "Ref", "S1": "+Elec", "S2": "+H$_2$", "S3": "+O$_2$", "S4": "+CCU", "S5": "+CCS", "S6": "+CCS"}
BASE = {"S1": "S0", "S2": "S1", "S3": "S2", "S4": "S3", "S5": "S3", "S6": "S4"}
W2, XL2, XR2 = 0.405, 0.082, 0.577
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MSTART = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])
C8 = [
    ("base", "Other process units", PAL["base"]),
    ("shift", "Water-gas shift", SHIFT),
    ("asu", "Air separation", ASU),
    ("coal", "Coal", PAL["coal"]),
    ("power", "Purchased electricity", PAL["power"]),
    ("carbon", "Carbon cost", PAL["carbon"]),
    ("re", "Wind & PV", PAL["re"]),
    ("bat", "Battery", PAL["bat"]),
    ("h2", "Electrolysis & H$_2$/O$_2$ storage", PAL["h2"]),
    ("ccs", "CO$_2$ capture & storage", PAL["ccs"]),
]
TCOST, TCI = f"Methanol cost ({CUR}/t)", "Carbon intensity (t CO$_2$e/t)"
DIA = dict(marker="D", ms=4.6, mfc="white", mec=INK, mew=1.1, ls="none", zorder=6)
ARW = dict(arrowstyle="-|>,head_length=0.30,head_width=0.16", color=MUTED, lw=0.65, shrinkA=1, shrinkB=1)
P_ = lambda c, l: Patch(fc=c, ec="white", lw=0.4, label=l)
Ln = lambda c, l, w=1.6, ls="-": Line2D([], [], color=c, lw=w, label=l, ls=ls)
NET = lambda l: Line2D([], [], **dict(DIA, ms=4.4), label=l)
sg = lambda v: f"{v:+.0f}".replace("-", "−") if abs(v) >= 0.5 else "0"
g1 = lambda v: f"{v:g}".replace("-", "−")


def table(name, key=None):
    def num(x):
        try:
            return float(x)
        except ValueError:
            return x if x != "" else None

    with open(DATA / f"{name}.csv", encoding="utf-8-sig", newline="") as f:
        rows = [
            {k: (v if k == key or k in ("scenario", "case", "item", "option") else num(v)) for k, v in r.items()}
            for r in csv.DictReader(f)
        ]
    return {r[key]: r for r in rows} if key else rows


def money(d, *keys):
    return {k: (v * K_ if isinstance(v, float) and (not keys or k in keys) else v) for k, v in d.items()}


def one_baseline():
    import matplotlib.text as mt
    import matplotlib._mathtext as mm

    if getattr(mt, "_en_baseline", False):
        return
    old, lay, vec = mt._get_text_metrics_with_cache, mt.Text._get_layout, mm.Output.to_vector
    state = dict(cap=False)

    def metrics(renderer, text, fontprop, ismath, dpi):
        w, h, d = old(renderer, text, fontprop, ismath, dpi)
        if state["cap"]:
            return w, old(renderer, "H", fontprop, False, dpi)[1], 0.0
        if ismath and ismath != "TeX" and "$" in text and "\\" not in text:
            _, h, d = old(renderer, re.sub(r"[$_^{}]", "", text), fontprop, False, dpi)
        return w, h, d

    def layout(self, renderer):
        state["cap"] = "\n" in self.get_text() and self._linespacing != "normal"
        try:
            return lay(self, renderer)
        finally:
            state["cap"] = False

    def to_vector(self):
        r = vec(self)
        e = float(np.ceil(self.box.height)) - self.box.height
        return r._replace(
            glyphs=[(*g[:-1], g[-1] - e) for g in r.glyphs], rects=[(x, y - e, w, h) for x, y, w, h in r.rects]
        )

    mt._get_text_metrics_with_cache, mt.Text._get_layout, mm.Output.to_vector, mt._en_baseline = (
        metrics,
        layout,
        to_vector,
        True,
    )


def lab(k):
    return "S0\n+CCS" if k == "S0C" else (f"{k}\n={BASE[k]}\n{SUB[k]}" if k in BASE else f"{k}\n{SUB[k]}")


def sub2(k):
    return "+CCS" if k == "S0C" else (f"={BASE[k]}{SUB[k]}" if k in BASE else SUB[k])


def xl(ks):
    return [lab(k) for k in ks]


def apply():
    one_baseline()
    plt.rcdefaults()
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [FONT, "DejaVu Sans"],
            "mathtext.fontset": "custom",
            "mathtext.rm": FONT,
            "mathtext.it": FONT + ":italic",
            "mathtext.bf": FONT + ":bold",
            "mathtext.default": "rm",
            "font.size": 8.0,
            "axes.labelsize": 8.4,
            "xtick.labelsize": 7.4,
            "ytick.labelsize": 7.4,
            "legend.fontsize": 7.1,
            "legend.title_fontsize": 7.3,
            "legend.frameon": False,
            "legend.handlelength": 1.25,
            "legend.handleheight": 0.78,
            "legend.columnspacing": 0.95,
            "legend.labelspacing": 0.34,
            "legend.borderaxespad": 0.2,
            "legend.handletextpad": 0.45,
            "axes.linewidth": 0.65,
            "lines.linewidth": 1.15,
            "xtick.major.width": 0.65,
            "ytick.major.width": 0.65,
            "xtick.major.size": 2.8,
            "ytick.major.size": 2.8,
            "xtick.minor.size": 1.6,
            "ytick.minor.size": 1.6,
            "hatch.linewidth": 0.5,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.edgecolor": INK,
            "axes.unicode_minus": True,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "savefig.facecolor": "white",
            "figure.facecolor": "white",
            "axes.labelpad": 3.5,
        }
    )


def ring(artist, width=1.6):
    """white rim around the markers, below the frame and the zero line"""
    rim = Line2D(artist.get_xdata(), artist.get_ydata())
    rim.update_from(artist)
    rim.set(mfc="white", mec="white", mew=artist.get_markeredgewidth() + width, zorder=3.55)
    artist.axes.add_line(rim)
    return artist


def _frame(ax):
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_linewidth(0.65)
        s.set_color(INK)


def cat(ax):
    _frame(ax)
    ax.tick_params(axis="y", direction="in", left=True, right=True, which="both")
    ax.tick_params(axis="x", direction="out", bottom=True, top=False, which="both")
    return ax


def cont(ax):
    _frame(ax)
    ax.tick_params(direction="in", top=True, right=True, which="both")
    ax.set_axisbelow(False)
    return ax


def year(ax, starts, length=2.2):
    ax.set_xticks([x for x in starts if 0 < x < 365], minor=True)
    ax.tick_params(axis="x", which="major", length=0)
    ax.tick_params(axis="x", which="minor", direction="in", length=length, bottom=True, top=True)


def panel(ax, letter, dx=-30.0, dy=4.5):
    tr = offset_copy(ax.transAxes, fig=ax.figure, x=dx, y=dy, units="points")
    t = ax.text(0, 1, letter, transform=tr, fontsize=10.5, fontweight="bold", ha="left", va="bottom", color=INK)
    return t


def centred(fig, handles, ncols, top, x=0.532, **kw):
    return fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(x, top),
        ncols=ncols,
        borderpad=0,
        borderaxespad=0,
        **dict(dict(columnspacing=1.5), **kw),
    )


def inside(ax, handles, loc="upper left", ncols=1, **kw):
    return ax.legend(
        handles=handles,
        loc=loc,
        ncols=ncols,
        borderaxespad=0.55,
        borderpad=0,
        **dict(dict(fontsize=7.1, columnspacing=1.1, handletextpad=0.45, labelspacing=0.32), **kw),
    )


def th(x):
    return (f"{x:,.0f}" if abs(round(x)) >= 10000 else f"{x:.0f}").replace("-", "−")


def on(fill):
    lum = lambda c: sum(
        w * (z / 12.92 if z <= 0.03928 else ((z + 0.055) / 1.055) ** 2.4)
        for w, z in zip((0.2126, 0.7152, 0.0722), matplotlib.colors.to_rgb(c))
    )
    b = lum(fill) + 0.05
    return "white" if 1.05 / b >= b / (lum(INK) + 0.05) - 0.05 else INK


def ylab2(ax, one, two, x=(-34.0, -25.9), fs=6.9):
    for s, dx in zip((one, two), x):
        ax.text(
            0,
            0.5,
            s,
            transform=offset_copy(ax.transAxes, fig=ax.figure, x=dx, y=0, units="points"),
            rotation=90,
            rotation_mode="anchor",
            ha="center",
            va="baseline",
            fontsize=fs,
        )


def thin(fig, lim=1.7, gap=0.36):
    """segments of a column: common edges, white gaps of one width, thin segments keep their full height"""
    white = lambda c: matplotlib.colors.to_hex(c) == "#ffffff"
    d = 72 / fig.dpi
    for ax in fig.axes:
        if not ax.containers and not any(p.get_gid() == "outline" for p in ax.patches):
            continue
        ux, uy = (1 / (abs(q) * d) for q in ax.transData.transform((1, 1)) - ax.transData.transform((0, 0)))
        columns = {}
        for q in ax.containers:
            for p in getattr(q, "patches", ()):
                if p.get_linewidth() and white(p.get_edgecolor()) and not white(p.get_facecolor()):
                    flat = q.orientation == "horizontal"
                    x = (p.get_y(), p.get_height()) if flat else (p.get_x(), p.get_width())
                    columns.setdefault((flat, *(round(z, 6) for z in x)), []).append(p)
        for (flat, *_), part in columns.items():
            along, across = (ux, uy) if flat else (uy, ux)
            seg = []
            for p in part:
                y, h, x, w = (p.get_x(), p.get_width(), p.get_y(), p.get_height()) if flat else (
                    p.get_y(), p.get_height(), p.get_x(), p.get_width()
                )
                k = p.get_linewidth() * across
                seg.append([min(y, y + h), max(y, y + h), x + k / 2, w - k, p])
            seg.sort(key=lambda q: (q[0], q[1]))
            size = [(q[1] - q[0]) / along for q in seg]
            for n in range(len(seg) - 1):
                y = seg[n][1]
                if abs(seg[n + 1][0] - y) > 1e-3 * along or abs(y) < 1e-3 * along:
                    continue
                low, high = size[n] < lim, size[n + 1] < lim
                a = gap / 2 if low == high else 0.0 if low else gap
                b = gap / 2 if low == high else 0.0 if high else gap
                seg[n][1] -= min(a, 0.3 * size[n]) * along
                seg[n + 1][0] += min(b, 0.3 * size[n + 1]) * along
            for y0, y1, x, w, p in seg:
                p.set_bounds(*((y0, x, y1 - y0, w) if flat else (x, y0, w, y1 - y0)))
                p.set_linewidth(0)
        for p in list(ax.patches):
            if p.get_gid() != "outline":
                continue
            lw = p.get_linewidth()
            p.set_gid(None)
            x, y, w, h = p.get_x(), p.get_y(), p.get_width(), p.get_height()
            if ax in getattr(fig, "_barh", ()):
                k = (lw + 0.6) * uy
                p.set_bounds(x, y + k / 2, w - lw / 2 * ux, h - k)
                continue
            k = (lw + 0.6) * ux
            p.set_bounds(x + k / 2, y - 4 * uy, w - k, h + (4 - lw / 2) * uy)
            if isinstance(p.get_linestyle(), tuple):
                x0, x1, top = p.get_x(), p.get_x() + p.get_width(), y + h
                on, off = (q * lw for q in p.get_linestyle()[1])
                p.set_edgecolor("none")
                edge = lw / 2 * ux
                for u, v, n in (
                    ((x0 - edge, x1 + edge), (top - lw / 2 * uy,) * 2, (x1 - x0) / ux + lw),
                    ((x0, x0), (top, y), h / uy),
                    ((x1, x1), (top, y), h / uy),
                ):
                    m = max(2, round((n + off) / (on + off)))
                    s = n / (m * (on + off) - off) / lw
                    ax.add_line(
                        Line2D(u, v, color=INK, lw=lw, ls=(0, (on * s, off * s)), dash_capstyle="butt", zorder=3.1, snap=False)
                    )


def level(fig):
    """first lines of the axis titles above each other stand on one vertical line"""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    for side in ("left", "right"):
        column = {}
        for ax in fig.axes:
            t = ax.yaxis.label
            if ax.yaxis.get_label_position() == side and t.get_text().strip() and ax.yaxis._autolabelpos:
                box = ax.get_window_extent(r)
                column.setdefault(round(box.x0 if side == "left" else box.x1), []).append((ax, t.get_window_extent(r)))
        for rows in column.values():
            far = min(b.x0 for _, b in rows) if side == "left" else max(b.x1 for _, b in rows)
            for ax, b in rows:
                ax.yaxis.labelpad += abs((b.x0 if side == "left" else b.x1) - far) * 72 / fig.dpi


def above(fig, z=3.6):
    for ax in fig.axes:
        for s in ax.spines.values():
            s.set_zorder(max(s.get_zorder(), z))
        for l in ax.lines:
            y = np.unique(np.asarray(l.get_ydata(), float))
            if (
                len(y) == 1
                and y[0] == 0
                and l.get_linestyle() == "-"
                and matplotlib.colors.to_hex(l.get_color()) == matplotlib.colors.to_hex(INK)
            ):
                l.set_zorder(max(l.get_zorder(), z))
    r = fig.canvas.get_renderer()
    d = 72 / fig.dpi
    for ax in fig.axes:
        B = [
            p
            for p in ax.patches
            if isinstance(p, matplotlib.patches.Rectangle)
            and p.get_height()
            and matplotlib.colors.to_hex(p.get_edgecolor()) == "#ffffff"
        ]
        for l in list(ax.lines):
            y = np.unique(np.asarray(l.get_ydata(), float))
            if len(y) != 1 or y[0] == 0 or not l.is_dashed() or l.get_zorder() > 3:
                continue
            v = ax.transData.transform((0, y[0]))[1]
            hit = [
                p.get_window_extent(r)
                for p in B
                if abs(p.get_window_extent(r).y1 - v) * d < 1.2
                and not any(
                    abs(q.get_x() - p.get_x()) < 1e-6 and q.get_y() >= p.get_y() + p.get_height() * 0.5 and q is not p
                    for q in B
                )
            ]
            if not hit:
                continue
            k = matplotlib.lines.Line2D(
                l.get_xdata(),
                l.get_ydata(),
                color=l.get_color(),
                lw=l.get_linewidth(),
                zorder=z - 0.05,
                transform=l.get_transform(),
            )
            k.update_from(l)
            k.set_zorder(z - 0.05)
            ax.add_line(k)
            u = 1 / d
            P = [
                matplotlib.path.Path(
                    [
                        (e.x0 - u, v - 3 * u),
                        (e.x1 + u, v - 3 * u),
                        (e.x1 + u, v + 3 * u),
                        (e.x0 - u, v + 3 * u),
                        (e.x0 - u, v - 3 * u),
                    ]
                )
                for e in hit
            ]
            inv = ax.transData.inverted()
            C = matplotlib.path.Path.make_compound_path(*[q.transformed(inv) for q in P])
            k.set_clip_path(C, ax.transData)


def bars(ax, x, parts, spec, width=0.58, inner=None, fmt=th, fs=FI, lw=0.6):
    pos = neg = 0.0
    for k, _, col in spec:
        v = parts.get(k) or 0.0
        if abs(v) < 1e-9:
            continue
        b0 = pos if v > 0 else neg
        ax.bar(x, v, width, bottom=b0, color=col, edgecolor="white", linewidth=lw, zorder=3)
        if inner is not None and v >= inner:
            ax.text(x, b0 + v / 2, fmt(v), ha="center", va="center", fontsize=fs, zorder=4, color=on(col))
        if v > 0:
            pos += v
        else:
            neg += v
    return pos, neg


def yt(ax, lo, hi, step, top=None, bot=None, fmt=th):
    ax.set_ylim(lo if bot is None else bot, hi if top is None else top)
    ax.set_yticks(np.arange(lo, hi + step / 2, step))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: fmt(v)))


def patches(spec):
    return [Patch(fc=c, ec="white", lw=0.4, label=l) for _, l, c in spec]


def ring2(ax, x, y, rim=0.0):
    ax.plot([x], [y], marker="o", ms=4.2, mfc="white", mec=INK, mew=0.9, ls="none", zorder=6)
    (o,) = ax.plot([x], [y], marker="o", ms=7.6, mfc="none", mec=INK, mew=0.55, ls="none", zorder=5.9)
    if rim:
        o.set_path_effects([pe.Stroke(linewidth=0.55 + 2 * rim, foreground="white"), pe.Normal()])


def months(ax, labels=True):
    ax.set_xlim(0, 365)
    ax.set_xticks(MSTART + 15, MON if labels else [""] * 12)
    year(ax, MSTART)
    for x in MSTART[1:]:
        ax.axvline(x, color=PAL["curt"], lw=0.4, zorder=0)


def write(fig, stem):
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    buf = io.BytesIO()
    fig.savefig(OUT / f"{stem}.pdf", dpi=min(600, ARGS.dpi))
    fig.savefig(OUT / f"{stem}.svg", dpi=min(600, ARGS.dpi), metadata={"Date": None})
    fig.savefig(OUT / f"{stem}.png", dpi=min(600, ARGS.dpi))
    fig.savefig(buf, format="png", dpi=ARGS.dpi)
    with Image.open(buf) as im:
        im.convert("RGB").save(OUT / f"{stem}.tif", compression="tiff_lzw", dpi=(ARGS.dpi, ARGS.dpi))
        return im.size


def warn(bad, text, stem):
    if bad:
        print(f"{stem}: {text}", "" if bad is True else bad)


def whole(fig):
    """dashed samples in the legends begin and end with a full dash"""
    for g in fig.findobj(matplotlib.legend.Legend):
        for h in g.legend_handles:
            if isinstance(h, Line2D) and h.is_dashed():
                x, (on, off) = h.get_xdata(), h._dash_pattern[1][:2]
                w = abs(x[-1] - x[0])
                s = min((w / (n * (on + off) - off) for n in range(2, 9)), key=lambda q: abs(np.log(q)))
                h.set_linestyle((0, (on * s / h.get_linewidth(), off * s / h.get_linewidth())))


def save(fig, stem, lim=1.7):
    OUT.mkdir(parents=True, exist_ok=True)
    w = fig.get_size_inches()[0] / MM
    assert abs(w - 183) < 0.6, (stem, w)
    for t in fig.findobj(matplotlib.text.Text):
        if t.get_va() == "center" and not t.get_rotation() and "\n" not in t.get_text():
            t.set_va("center_baseline")
    level(fig)
    fig.canvas.draw()
    thin(fig, getattr(fig, "_lim", lim))
    above(fig)
    whole(fig)
    r = fig.canvas.get_renderer()
    fb = fig.bbox
    off = []
    for t in fig.findobj(
        lambda o: (isinstance(o, matplotlib.text.Text) and o.get_visible() and o.get_text().strip())
        or isinstance(o, matplotlib.legend.Legend)
    ):
        e = t.get_window_extent(r)
        if e.x0 < fb.x0 - 1 or e.x1 > fb.x1 + 1 or e.y0 < fb.y0 - 1 or e.y1 > fb.y1 + 1:
            off.append(
                (
                    t.get_text() if isinstance(t, matplotlib.text.Text) else "legend",
                    round(max(fb.x0 - e.x0, e.x1 - fb.x1, fb.y0 - e.y0, e.y1 - fb.y1) / fig.dpi * 25.4, 2),
                )
            )
    warn(off, "text outside the page", stem)
    for ax in fig.axes:
        for labs in (ax.get_xticklabels(), ax.get_yticklabels()):
            ex = [(l.get_text(), l.get_window_extent(r)) for l in labs if l.get_visible() and l.get_text().strip()]
            hit = [(p[0], q[0]) for j, p in enumerate(ex) for q in ex[j + 1 :] if p[1].overlaps(q[1])]
            warn(hit, "tick labels overlap", stem)
    lg = list(fig.legends)
    for i, a in enumerate(lg):
        for b in lg[i + 1 :]:
            warn(a.get_window_extent(r).overlaps(b.get_window_extent(r)), "legends overlap", stem)
    write(fig, stem)
    print("wrote", stem, f"{w:.0f} x {fig.get_size_inches()[1] / MM:.0f} mm, {CUR}")
    plt.close(fig)
