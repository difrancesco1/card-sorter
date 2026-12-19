"""Shaded renders (iso, side, top, iso-from-behind) of any card-sorter model module.

Usage: python tools/render_shaded.py cad/v0_1 [out_dir]
The model module must expose `parts` (name -> (Workplane, group)) and GROUP_COLORS,
like cad/v0_1/card_sorter.py.
"""
import importlib.util
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

model_dir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "cad/v0_1")
out_dir = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(model_dir, "out"))
os.makedirs(out_dir, exist_ok=True)
sys.path.insert(0, model_dir)
spec = importlib.util.spec_from_file_location("model", os.path.join(model_dir, "card_sorter.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

LIGHT = np.array([0.4, -0.6, 0.7])
LIGHT /= np.linalg.norm(LIGHT)


def tris(wp, tol=0.4):
    out = []
    for solid in wp.vals():
        verts, faces = solid.tessellate(tol, 0.3)
        v = np.array([p.toTuple() for p in verts])
        for f in faces:
            out.append(v[list(f)])
    return out


MESH = []
for name, (wp, grp) in cs.parts.items():
    rgb = np.array(matplotlib.colors.to_rgb(cs.GROUP_COLORS[grp]))
    alpha = 0.45 if grp == "card" else 1.0
    for t in tris(wp):
        n = np.cross(t[1] - t[0], t[2] - t[0])
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        shade = 0.45 + 0.55 * abs(np.dot(n / nn, LIGHT))
        MESH.append((t, (*np.clip(rgb * shade, 0, 1), alpha)))

allpts = np.vstack([t for t, _ in MESH])
lo, hi = allpts.min(0), allpts.max(0)

VIEWS = {"iso": (24, -55), "iso_back": (24, 125), "side": (0, -90), "top": (90, -90), "end": (0, 0)}

for vname, (elev, azim) in VIEWS.items():
    fig = plt.figure(figsize=(12, 8), dpi=130)
    ax = fig.add_subplot(projection="3d", proj_type="ortho")
    ax.add_collection3d(Poly3DCollection([t for t, _ in MESH], facecolors=[c for _, c in MESH],
                                         edgecolors="none", linewidths=0))
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    size = hi - lo
    ax.set_title(f"{os.path.basename(model_dir)}  |  {vname}  |  {size[0]:.0f} x {size[1]:.0f} x {size[2]:.0f} mm",
                 loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, f"shaded_{vname}.png"), facecolor="white")
    plt.close(fig)
print("wrote shaded renders to", out_dir)
