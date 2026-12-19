"""
Two-bin trading card sorter — rough parametric layout (v0.1)

Units: millimetres.  Axes: X = card travel direction, Y = across the card,
Z = up.  Cards travel short-edge first, face up, fed from the BOTTOM of the
stack, photographed from above, then sent to Bin A (match) or Bin B (reject).

Run:  python card_sorter.py      -> writes out/card_sorter.step + out/*.png
Edit the PARAMETERS block and re-run to resize everything.
"""
import os
import numpy as np
import cadquery as cq
from cadquery import Vector

# ----------------------------------------------------------------- PARAMETERS
CARD_W = 63.0          # standard TCG card width  (across travel)
CARD_L = 88.0          # standard TCG card length (along travel)
CLEAR = 3.0            # side clearance per side (sleeves need ~4)
CH_W = CARD_W + 2 * CLEAR   # channel inner width
WALL = 3.0
PATH_Z = 70.0          # height of the card path (top of guide plate)
STACK_H = 70.0         # hopper wall height above path (~150 unsleeved cards)
FEED_GAP = 0.3         # gap under separation roller (~1 card; tune per sleeve)
CAM_HEIGHT = 85.0      # lens height above card (Pi Cam 3 Wide covers card at ~60+)
FLAP_LEN = 40.0
FLAP_REJECT_ANGLE = -32.0   # degrees, flap tipped down -> Bin B

# key X stations along the path
X_HOPPER0 = 6.0
X_HOPPER1 = X_HOPPER0 + WALL + CARD_L + 4 + WALL      # hopper outer end
X_PICKUP = X_HOPPER0 + 58                              # pickup roller centre
X_NIP1 = X_HOPPER1 + 14
# Nips MUST be closer together than a card is long, so a parked card is always
# gripped by at least one pair.  At this spacing a centred card overlaps each
# nip line by 2 mm and is held by both while it is photographed.
NIP_SPACING = CARD_L - 4
X_NIP2 = X_NIP1 + NIP_SPACING
X_PLATEN0 = X_NIP1 + 9
X_PLATEN1 = X_NIP2 - 9
X_PIVOT = X_NIP2 + 12
X_BINB0 = X_PIVOT + 2
X_BINA0 = X_PIVOT + FLAP_LEN + 6           # bin A starts past the flap's swing
BIN_IN = CARD_L + 6                         # bin inner length
X_END = X_BINA0 + BIN_IN + 2 * WALL
HALF = CH_W / 2


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_y(x, z, r, length, yc=0.0):
    """Cylinder whose axis runs along Y, centred on yc."""
    s = cq.Solid.makeCylinder(r, length, Vector(x, yc - length / 2, z), Vector(0, 1, 0))
    return cq.Workplane("XY").add(s)


def cyl_z(x, y, z0, r, h):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(r, h, Vector(x, y, z0), Vector(0, 0, 1)))


def open_tray(x0, x1, y0, y1, z0, z1, t=WALL, open_front=True, open_top=True):
    """Bin/tray: floor + side walls + back wall; front (low-X) and top open."""
    s = box(x0, x1, y0, y1, z0, z0 + t)                       # floor
    s = s.union(box(x0, x1, y0, y0 + t, z0, z1))              # side
    s = s.union(box(x0, x1, y1 - t, y1, z0, z1))              # side
    s = s.union(box(x1 - t, x1, y0, y1, z0, z1))              # back stop
    if not open_front:
        s = s.union(box(x0, x0 + t, y0, y1, z0, z1))
    return s


# ------------------------------------------------------------------- parts
parts = {}   # name -> (workplane, group)

# 1 base plate
parts["base"] = (box(0, X_END + 4, -62, 62, 0, 4), "frame")

# 2 input hopper: floor with roller slot, back wall, side walls, front gate
hz = PATH_Z
hop = box(X_HOPPER0, X_HOPPER1, -HALF - WALL, HALF + WALL, hz - WALL, hz)
hop = hop.cut(box(X_PICKUP - 14, X_PICKUP + 14, -27, 27, hz - WALL - 1, hz + 1))   # roller window
hop = hop.union(box(X_HOPPER0, X_HOPPER0 + WALL, -HALF - WALL, HALF + WALL, hz, hz + STACK_H))
hop = hop.union(box(X_HOPPER0, X_HOPPER1, -HALF - WALL, -HALF, hz, hz + STACK_H))
hop = hop.union(box(X_HOPPER0, X_HOPPER1, HALF, HALF + WALL, hz, hz + STACK_H))
# front wall stops above the separation roller, which forms the exit gate
hop = hop.union(box(X_HOPPER1 - WALL, X_HOPPER1, -HALF - WALL, HALF + WALL, hz + 13, hz + STACK_H))
# hopper legs
for xl in (X_HOPPER0, X_HOPPER1 - WALL):
    for yl in (-HALF - WALL, HALF):
        hop = hop.union(box(xl, xl + WALL, yl, yl + WALL, 4, hz - WALL))
parts["hopper"] = (hop, "hopper")

# card stack (reference only)
parts["card_stack"] = (box(X_HOPPER0 + WALL + 2, X_HOPPER0 + WALL + 2 + CARD_L,
                           -CARD_W / 2, CARD_W / 2, hz, hz + 30), "card")

# 3 pickup roller (rubber) + shaft — crowns 1 mm above the hopper floor
r_pick = 12
parts["pickup_roller"] = (cyl_y(X_PICKUP, hz - r_pick + 1, r_pick, 50)
                          .union(cyl_y(X_PICKUP, hz - r_pick + 1, 2.5, 2 * HALF + 20)), "roller")
# 4 N20 gear motor on the shaft end
mz = hz - r_pick + 1
parts["pickup_motor"] = (box(X_PICKUP - 6, X_PICKUP + 6, HALF + 10, HALF + 34, mz - 5, mz + 5)
                         .union(cyl_y(X_PICKUP, mz, 6, 14, yc=HALF + 41)), "motor")

# 5 separation (retard) roller at the hopper exit — lets only 1 card pass
X_SEP = X_HOPPER1 - WALL / 2
parts["sep_roller"] = (cyl_y(X_SEP, hz + 6 + FEED_GAP, 6, 40)
                       .union(cyl_y(X_SEP, hz + 6 + FEED_GAP, 2, 2 * HALF + 12)), "roller")

# 6 transport guide plate + side rails (hopper exit -> diverter)
gp = box(X_HOPPER1, X_PIVOT - 3, -HALF - WALL, HALF + WALL, hz - WALL, hz)
for xn in (X_NIP1, X_NIP2):
    gp = gp.cut(box(xn - 9, xn + 9, -22, 22, hz - WALL - 1, hz + 1))
gp = gp.union(box(X_HOPPER1, X_PIVOT - 3, -HALF - WALL, -HALF, hz, hz + 4))
gp = gp.union(box(X_HOPPER1, X_PIVOT - 3, HALF, HALF + WALL, hz, hz + 4))
for xl in (X_HOPPER1 + 4, X_PIVOT - 10):
    for yl in (-HALF - WALL, HALF):
        gp = gp.union(box(xl, xl + WALL, yl, yl + WALL, 4, hz - WALL))
parts["guide_plate"] = (gp, "frame")

# 7 / 12 nip roller pairs: full-width driven lower roller + two NARROW upper
# idler wheels that only touch the card's side borders, so the camera still
# sees the whole card face while it is gripped.
def nip(x):
    r = 8
    s = cyl_y(x, hz - r, r, 40).union(cyl_y(x, hz - r, 2, 2 * HALF + 16))
    for yw in (-CARD_W / 2 + 4, CARD_W / 2 - 4):
        s = s.union(cyl_y(x, hz + r + 0.3, r, 6, yc=yw))
    s = s.union(cyl_y(x, hz + r + 0.3, 2, 2 * HALF + 16))
    return s
parts["nip1"] = (nip(X_NIP1), "roller")
parts["nip2"] = (nip(X_NIP2), "roller")

# 8 imaging platen (matte black insert) + card-present IR sensor
gp = gp.cut(box(X_PLATEN0 + 4, X_PLATEN1 - 4, -CARD_W / 2 - 2, CARD_W / 2 + 2, hz - 1, hz + 1))
parts["guide_plate"] = (gp, "frame")
parts["platen"] = (box(X_PLATEN0 + 4, X_PLATEN1 - 4, -CARD_W / 2 - 2, CARD_W / 2 + 2, hz - 1, hz - 0.2), "camera")
parts["ir_sensor"] = (box(X_PLATEN1 - 14, X_PLATEN1 - 6, -4, 4, hz - 12, hz - WALL), "electronics")

# 9 camera hood — open-bottom shell over the platen, blocks ambient light
# Spans both nips; side skirts drop to just above the path, end walls stop
# at path+20 to clear the idler wheels (card entry/exit openings).
hx0, hx1 = X_NIP1 - 12, X_NIP2 + 12
hood = box(hx0, hx1, -HALF - 12, HALF + 12, hz + 5, hz + CAM_HEIGHT + 14)
hood = hood.cut(box(hx0 + 2, hx1 - 2, -HALF - 10, HALF + 10, hz + 4, hz + CAM_HEIGHT + 12))
for xe in (hx0 - 1, hx1 - 3):
    hood = hood.cut(box(xe, xe + 4, -HALF - 10, HALF + 10, hz + 4, hz + 20))
parts["camera_hood"] = (hood, "camera")

# 10 Pi Camera Module 3 (Wide) — board + lens pointing down
xc = (X_NIP1 + X_NIP2) / 2
cz = hz + CAM_HEIGHT
parts["camera"] = (box(xc - 12.5, xc + 12.5, -12, 12, cz + 2, cz + 4)
                   .union(cyl_z(xc, 0, cz - 4, 4.5, 6)), "camera")

# 11 diffused LED bars, one each side, angled light avoids foil glare
leds = None
for side in (-1, 1):
    bar = box(xc - 42, xc + 42, -4, 4, -3, 3)
    bar = bar.rotate((0, 0, 0), (1, 0, 0), side * 35).translate((0, side * (HALF + 5), hz + 38))
    leds = bar if leds is None else leds.union(bar)
parts["led_bars"] = (leds, "camera")

# 13 diverter flap — drawn flat (MATCH position)
flap = box(X_PIVOT, X_PIVOT + FLAP_LEN, -HALF + 1, HALF - 1, hz - 2, hz)
flap = flap.union(cyl_y(X_PIVOT, hz - 2, 2.5, 2 * HALF + 10))
parts["diverter"] = (flap, "diverter")
flap_reject = flap.rotate((X_PIVOT, 0, hz - 2), (X_PIVOT, 1, hz - 2), -FLAP_REJECT_ANGLE)

# 14 SG90 servo on the pivot shaft
parts["servo"] = (box(X_PIVOT - 6, X_PIVOT + 17, HALF + 6, HALF + 18.5, hz - 2 - 22, hz - 2 + 4)
                  , "motor")

# 15 Bin A (MATCH) — straight ahead at path height
parts["bin_a"] = (open_tray(X_BINA0, X_END, -HALF - WALL - 2, HALF + WALL + 2, hz - 8, hz + 38), "bins")
for xl in (X_BINA0, X_END - WALL):
    for yl in (-HALF - 2 * WALL - 2, HALF + WALL + 2):     # outboard legs clear Bin B
        parts["bin_a"] = (parts["bin_a"][0].union(box(xl, xl + WALL, yl, yl + WALL, 4, hz - 8)), "bins")
# 16 Bin B (REJECT) — underneath, card drops off the tipped flap
parts["bin_b"] = (open_tray(X_BINB0, X_BINB0 + BIN_IN + 2 * WALL, -HALF - WALL - 2, HALF + WALL + 2, 6, 58), "bins")

# 17 Raspberry Pi 5 under the hopper
px0 = X_HOPPER0 + 8
parts["pi5"] = (box(px0, px0 + 85, -28, 28, 12, 14)
                .union(box(px0 + 62, px0 + 85, -26, 26, 14, 30))      # USB/ethernet stack
                .union(box(px0 + 20, px0 + 50, -15, 15, 14, 24)), "electronics")   # cooler
# 18 NEMA17 stepper under the platen, drives both lower nip rollers via GT2 belt
sx = X_NIP1 + 12
parts["stepper"] = (box(sx, sx + 42, -21, 21, 6, 40)
                    .union(cyl_y(sx + 21, 23, 2.5, 24, yc=33)), "motor")
# belt (thin loop around stepper pulley and both nip pulleys, outboard of rail)
belt_y = HALF + 12
pts = [(sx + 21, 23), (X_NIP1, hz - 8), (X_NIP2, hz - 8)]
belt = None
for (xa, za), (xb, zb) in zip(pts, pts[1:] + pts[:1]):
    L = float(np.hypot(xb - xa, zb - za))
    ang = float(np.degrees(np.arctan2(zb - za, xb - xa)))
    seg = box(0, L, -3, 3, -0.5, 0.5).rotate((0, 0, 0), (0, 1, 0), -ang).translate((xa, belt_y, za))
    belt = seg if belt is None else belt.union(seg)
parts["belt"] = (belt, "motor")

# reference card resting on the platen (being photographed)
parts["card_on_platen"] = (box(xc - CARD_L / 2, xc + CARD_L / 2, -CARD_W / 2, CARD_W / 2, hz, hz + 0.4), "card")

LABELS = {
    "hopper": "Input hopper (cards face-up)",
    "pickup_roller": "Pickup roller - feeds bottom card",
    "pickup_motor": "Pickup gear motor (N20)",
    "sep_roller": "Separation roller - blocks double feeds",
    "guide_plate": "Guide plate + side rails",
    "nip1": "Nip rollers #1",
    "platen": "Imaging platen (card stops here)",
    "ir_sensor": "Card-present IR sensor",
    "camera_hood": "Camera hood (blocks ambient light)",
    "camera": "Pi Camera Module 3 Wide",
    "led_bars": "Angled diffused LED bars",
    "nip2": "Nip rollers #2",
    "diverter": "Diverter flap",
    "servo": "SG90 servo (flap)",
    "bin_a": "Bin A - MATCH",
    "bin_b": "Bin B - REJECT",
    "pi5": "Raspberry Pi 5",
    "stepper": "NEMA17 stepper",
    "belt": "GT2 belt to nips",
}

GROUP_COLORS = {
    "frame": "#8a8f98", "hopper": "#2f6fd6", "roller": "#e07a1f", "motor": "#b0428f",
    "camera": "#7b4fd6", "diverter": "#d63a3a", "bins": "#1f9e5a",
    "electronics": "#0f8f8f", "card": "#c9a227",
}


# ------------------------------------------------------------ STEP export
def export_step(path):
    assy = cq.Assembly(name="card_sorter")
    for name, (wp, grp) in parts.items():
        c = GROUP_COLORS[grp]
        rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        assy.add(wp, name=name, color=cq.Color(*rgb, 1.0 if grp != "card" else 0.5))
    assy.export(path)


# ------------------------------------------------------- wireframe render
def edge_polylines(wp):
    out = []
    for e in wp.val().Edges() if len(wp.vals()) == 1 else [e for v in wp.vals() for e in v.Edges()]:
        n = 2 if e.geomType() == "LINE" else 28
        out.append(np.array([e.positionAt(t).toTuple() for t in np.linspace(0, 1, n)]))
    return out


if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    export_step("out/card_sorter.step")
    print("overall L x W x H (mm):", round(X_END + 4), 124,
          round(max(PATH_Z + CAM_HEIGHT + 14, PATH_Z + STACK_H)))
    print("X stations:", dict(hopper_end=X_HOPPER1, nip1=X_NIP1, platen=(X_PLATEN0, X_PLATEN1),
                              nip2=X_NIP2, pivot=X_PIVOT, binA=X_BINA0, end=X_END))
