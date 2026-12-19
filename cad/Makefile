MODEL ?= v0_1
PY ?= python3

.PHONY: cad check setup
setup:
	$(PY) -m pip install -r requirements.txt

# Build STEP + wireframe sheet + shaded renders + design checks for $(MODEL)
cad:
	cd $(MODEL) && $(PY) card_sorter.py && $(PY) render_views.py
	$(PY) tools/render_shaded.py $(MODEL)
	$(PY) tools/check_design.py $(MODEL)

check:
	$(PY) tools/check_design.py $(MODEL)
