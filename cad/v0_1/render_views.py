"""Render labeled wireframe drawing sheet for the card sorter model."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

import card_sorter as cs

ORDER = ["hopper", "pickup_roller", "pickup_motor", "sep_roller", "guide_plate", "nip1",
         "platen", "ir_sensor", "camera_hood", "camera", "led_bars", "nip2", "diverter",
         "servo", "bin_a", "bin_b", "pi5", "stepper", "belt"]
NUM = {n: i + 1 for i, n in enumerate(ORDER)}

# cache polylines
POLY = {n: cs.edge_polylines(wp) for n, (wp, g) in cs.parts.items()}
POLY_REJECT = cs.edge_polylines(cs.flap_reject)


def bb(name):
    wp = cs.parts[name][0]
    b = wp.vals()[0].BoundingBox()
    for v in wp.vals()[1:]:
        b = b.add(v.BoundingBox())
    return b


def iso_proj(p, az=-38, el=24):
    a, e = np.radians(az), np.radians(el)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    q = (Rx @ Rz @ np.asarray(p).T).T
    return q[:, [0, 2]]


def side_proj(p):   # looking from -Y: X right, Z up
    p = np.asarray(p)
    return p[:, [0, 2]]


def top_proj(p):    # looking down: X right, Y up
    p = np.asarray(p)
    return p[:, [0, 1]]


def draw(ax, proj, lw=0.7, show_reject=True):
    for n, (wp, g) in cs.parts.items():
        c = cs.GROUP_COLORS[g]
        ls = (0, (3, 2)) if g == "card" else "-"
        for pl in POLY[n]:
            q = proj(pl)
            ax.plot(q[:, 0], q[:, 1], color=c, lw=lw, ls=ls, alpha=0.95 if g != "frame" else 0.7)
    if show_reject:
        for pl in POLY_REJECT:
            q = proj(pl)
            ax.plot(q[:, 0], q[:, 1], color=cs.GROUP_COLORS["diverter"], lw=lw, ls=(0, (2, 2)), alpha=0.8)
    ax.set_aspect("equal")
    ax.axis("off")


def bubble(ax, xy, txt_xy, num, color):
    ax.annotate(str(num), xy=xy, xytext=txt_xy, fontsize=8.5, fontweight="bold", color="white",
                ha="center", va="center",
                bbox=dict(boxstyle="circle,pad=0.25", fc=color, ec="none"),
                arrowprops=dict(arrowstyle="-", color=color, lw=0.8, shrinkA=0, shrinkB=0))


def anchor(name, where="center"):
    b = bb(name)
    c = np.array([(b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2])
    if where == "top":
        c[2] = b.zmax
    if where == "front":   # -Y face
        c[1] = b.ymin
    if where == "back":
        c[1] = b.ymax
    return c


# ---------- sheet
fig = plt.figure(figsize=(17, 11), dpi=150)
fig.patch.set_facecolor("white")
gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1], height_ratios=[1.15, 1],
                      left=0.02, right=0.98, top=0.93, bottom=0.03, wspace=0.04, hspace=0.08)
ax_iso = fig.add_subplot(gs[0, 0])
ax_side = fig.add_subplot(gs[1, 0])
ax_top = fig.add_subplot(gs[1, 1])
ax_leg = fig.add_subplot(gs[0, 1])
ax_leg.axis("off")

fig.suptitle("Two-Bin Card Sorter  —  rough layout v0.1  (wireframe, mm)", fontsize=17,
             fontweight="bold", x=0.02, ha="left")

# ISO
draw(ax_iso, iso_proj)
ax_iso.set_title("Isometric", loc="left", fontsize=11, color="#444")
iso_anchor_spec = {   # part: (anchor mode, label offset in projected units)
    "hopper": ("top", (-40, 40)), "pickup_roller": ("front", (-40, -30)),
    "pickup_motor": ("back", (-10, 45)), "sep_roller": ("top", (10, 70)),
    "guide_plate": ("front", (-10, -55)), "nip1": ("front", (5, -45)),
    "platen": ("front", (-30, -60)), "ir_sensor": ("front", (10, -70)),
    "camera_hood": ("top", (0, 30)), "camera": ("top", (35, 40)),
    "led_bars": ("front", (-55, 15)), "nip2": ("front", (15, -50)),
    "diverter": ("front", (10, -55)), "servo": ("back", (20, 50)),
    "bin_a": ("top", (25, 35)), "bin_b": ("front", (35, -45)),
    "pi5": ("front", (-20, -75)), "stepper": ("front", (-45, -60)),
    "belt": ("back", (5, 55)),
}
for n, (mode, off) in iso_anchor_spec.items():
    p = iso_proj([anchor(n, mode)])[0]
    bubble(ax_iso, p, (p[0] + off[0], p[1] + off[1]), NUM[n], cs.GROUP_COLORS[cs.parts[n][1]])
ax_iso.margins(0.06)

# SIDE
draw(ax_side, side_proj)
ax_side.set_title("Side elevation (card path left → right)", loc="left", fontsize=11, color="#444")
hz = cs.PATH_Z
# card path arrows
ax_side.add_patch(FancyArrowPatch((cs.X_HOPPER0 + 20, hz + 3), (cs.X_END - 15, hz + 3),
                                  arrowstyle="-|>", mutation_scale=14, color="#c9a227", lw=1.6, ls="--"))
ax_side.text((cs.X_BINA0 + cs.X_END) / 2, hz + 8, "MATCH → Bin A\n(flap flat)", fontsize=8,
             color=cs.GROUP_COLORS["bins"], ha="center", va="bottom", fontweight="bold",
             bbox=dict(fc="white", ec="none", pad=1.5))
ax_side.add_patch(FancyArrowPatch((cs.X_PIVOT + 30, hz - 22), (cs.X_PIVOT + 60, 20),
                                  arrowstyle="-|>", mutation_scale=14, color="#d63a3a", lw=1.4, ls="--"))
ax_side.text(cs.X_PIVOT + 64, 30, "REJECT → Bin B\n(flap tipped 32°)", fontsize=8,
             color="#d63a3a", ha="left", va="center", fontweight="bold",
             bbox=dict(fc="white", ec="none", pad=1.5))
side_spec = {
    "hopper": ("center", (-40, 40)), "pickup_roller": ("center", (-30, -28)),
    "sep_roller": ("center", (-22, 52)), "nip1": ("center", (-4, 92)),
    "camera": ("center", (-70, 18)), "led_bars": ("center", (-66, 4)),
    "camera_hood": ("top", (40, 14)), "nip2": ("center", (10, 92)),
    "diverter": ("center", (30, 50)), "bin_a": ("top", (30, 14)),
    "bin_b": ("center", (80, -22)), "pi5": ("center", (0, -38)),
    "stepper": ("center", (-34, -38)), "ir_sensor": ("center", (40, -44)),
    "servo": ("center", (14, -48)), "belt": ("center", (-30, -10)),
}
for n, (mode, off) in side_spec.items():
    p = side_proj([anchor(n, mode)])[0]
    bubble(ax_side, p, (p[0] + off[0], p[1] + off[1]), NUM[n], cs.GROUP_COLORS[cs.parts[n][1]])


def dim(ax, p0, p1, txt, off, horizontal=True):
    if horizontal:
        y = p0[1] + off
        ax.annotate("", (p0[0], y), (p1[0], y), arrowprops=dict(arrowstyle="<->", lw=0.8, color="#333"))
        ax.text((p0[0] + p1[0]) / 2, y - 3, txt, ha="center", va="top", fontsize=8, color="#333")
    else:
        x = p0[0] + off
        ax.annotate("", (x, p0[1]), (x, p1[1]), arrowprops=dict(arrowstyle="<->", lw=0.8, color="#333"))
        ax.text(x - 3, (p0[1] + p1[1]) / 2, txt, ha="right", va="center", fontsize=8, color="#333", rotation=90)


L = cs.X_END + 4
H = max(hz + cs.CAM_HEIGHT + 14, hz + cs.STACK_H)
dim(ax_side, (0, 0), (L, 0), f"{L:.0f}", -22)
dim(ax_side, (0, 0), (0, H), f"{H:.0f}", -14, horizontal=False)
dim(ax_side, (L, 0), (L, hz), f"path {hz:.0f}", 14, horizontal=False)
ax_side.margins(0.05)

# TOP
draw(ax_top, top_proj, lw=0.55, show_reject=False)
ax_top.set_title("Top view", loc="left", fontsize=11, color="#444")
dim(ax_top, (0, -62), (L, -62), f"{L:.0f}", -10)
dim(ax_top, (L, -62), (L, 62), "124", 22, horizontal=False)
ax_top.margins(0.06)

# LEGEND / NOTES
y = 0.98
ax_leg.text(0.0, y, "Parts", fontsize=12, fontweight="bold", va="top", transform=ax_leg.transAxes)
y -= 0.055
for n in ORDER:
    col = cs.GROUP_COLORS[cs.parts[n][1]]
    ax_leg.text(0.0, y, f"{NUM[n]:>2}", fontsize=9, fontweight="bold", color="white", va="center",
                ha="center", transform=ax_leg.transAxes,
                bbox=dict(boxstyle="circle,pad=0.2", fc=col, ec="none"))
    ax_leg.text(0.04, y, cs.LABELS[n], fontsize=9.5, va="center", transform=ax_leg.transAxes)
    y -= 0.039
notes = (
    "Card flow: stack face-up → pickup roller pulls the bottom card →\n"
    "separation roller holds back the next one → nips #1 push it onto\n"
    "the platen → IR sensor + step count park it centred, gripped by\n"
    "BOTH nips (spacing 84 < card 88) → photo → nips eject →\n"
    "flap flat = Bin A (match), flap tipped = Bin B (reject).\n"
    "Upper nip idlers are narrow wheels on the card borders, so the\n"
    "camera sees the full face.  Dashed gold = reference cards.\n"
    "Dashed red = flap in reject position.\n"
    f"Footprint ≈ {L:.0f} × 124 × {H:.0f} mm. Everything except motors,\n"
    "rollers and electronics is 3D-printable."
)
ax_leg.text(0.0, y - 0.005, notes, fontsize=8.3, va="top", color="#333", transform=ax_leg.transAxes,
            linespacing=1.35)

fig.savefig("out/card_sorter_wireframe.png", dpi=150, facecolor="white")
print("ok")
