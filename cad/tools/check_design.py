"""Quick design-rule checks for a card-sorter model module.

Usage: python tools/check_design.py cad/v0_1
Prints PASS/FAIL for rules from the project brief so every CAD change gets the same checks.
"""
import importlib.util
import os
import sys

model_dir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "cad/v0_1")
sys.path.insert(0, model_dir)
spec = importlib.util.spec_from_file_location("model", os.path.join(model_dir, "card_sorter.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

# overall bounding box of everything except reference cards
bb = None
for name, (wp, grp) in cs.parts.items():
    if grp == "card":
        continue
    for v in wp.vals():
        b = v.BoundingBox()
        bb = b if bb is None else bb.add(b)
L, W, H = bb.xlen, bb.ylen, bb.zlen

TARGET = (300.0, 100.0, 130.0)   # brief: ~26-30 x 10 x 13 cm (upper end)
results = [
    ("Roller pairs closer than a card is long", cs.NIP_SPACING < cs.CARD_L,
     f"spacing {cs.NIP_SPACING:.0f} mm vs card {cs.CARD_L:.0f} mm"),
    ("Length within target", L <= TARGET[0], f"{L:.0f} mm vs {TARGET[0]:.0f}"),
    ("Width within target", W <= TARGET[1], f"{W:.0f} mm vs {TARGET[1]:.0f}"),
    ("Height within target", H <= TARGET[2], f"{H:.0f} mm vs {TARGET[2]:.0f}"),
]
for label, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {detail}")
print(f"overall {L:.0f} x {W:.0f} x {H:.0f} mm")
