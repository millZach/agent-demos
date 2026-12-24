# Everything the scenes load that is not code: baked from our own scripts and public data, on the processor. On the machine, in the project folder:
#   make -f tools/bake.mk -k -j4        bakes only what is missing or older than its script      -n  only says what that would be
# Every step has its own log, logs/bake_<name>.log. One at a time on six slow processors all of it took 9 minutes and up to 5 GB of memory (skin; tex 4, er 3, the rest about 1 or less).
SHELL := /bin/bash
PY := py/bin/python
export PYTHONUNBUFFERED := 1
export OMP_NUM_THREADS ?= 4
export NUMBA_NUM_THREADS ?= 4
export OPENBLAS_NUM_THREADS ?= 4
P := person/out
S := skin/out
C := assets/cell
D := out/dna
HAIR := head side tails strand loose brows lashes down
CROWD := c0 c1 c2 c3 c4 c5 c6 c7 c8 c9
# $(call run,name,command): runs it with a log, says time and top memory, and fails when the wanted file is not new
run = @mkdir -p logs $(@D); touch logs/.bake_$(1); if nice -n 10 /usr/bin/time -f "%e s, top memory %M kB" $(2) > logs/bake_$(1).log 2>&1 && [ $@ -nt logs/.bake_$(1) ]; then echo "$$(date +%T)   done $(1): $$(tail -1 logs/bake_$(1).log)"; else echo "$$(date +%T)   FAILED $(1), last lines of logs/bake_$(1).log:"; tail -6 logs/bake_$(1).log; exit 1; fi

.PHONY: all person skin cell dna
.DELETE_ON_ERROR:
all: person skin cell dna
person: $(P)/cheek.npz $(P)/eye.png $(P)/rings.png $(P)/beads.npz $(P)/spray.npz $(P)/shirt.npz $(P)/tex/face_colour.png $(HAIR:%=$(P)/hair_%.npz)
skin: $(S)/plan.json
cell: $(C)/mt.npz $(C)/actin.npz $(C)/npc.npz $(C)/ribo.npz $(C)/cage.npz $(C)/c9.npz $(C)/mito0_in.npz $(C)/er_ribo.npz $(C)/wall_ribo.npz
dna: $(D)/helix.npy $(D)/spool_a.npz $(D)/hero_atoms.npz $(D)/water.npz

# --- her
$(P)/ict.npz: person/prep.py | ref/ICT-FaceKit/FaceXModel
	$(call run,ict,$(PY) person/prep.py)
$(P)/shape.npy: person/shape.py | $(P)/ict.npz
	$(call run,shape,$(PY) person/shape.py)
$(P)/cheek.npz: person/cheek.py | $(P)/shape.npy
	$(call run,cheek,$(PY) person/cheek.py)
$(P)/eye.png: person/things.py | $(P)/shape.npy
	$(call run,eye,$(PY) person/things.py eye)
$(P)/rings.png: person/things.py | $(P)/shape.npy
	$(call run,rings,$(PY) person/things.py rings)
$(P)/beads.npz: person/things.py $(P)/shape.npy
	$(call run,beads,$(PY) person/things.py beads)
$(P)/spray.npz: person/things.py $(P)/beads.npz $(S)/plan.json $(HAIR:%=$(P)/hair_%.npz)
	$(call run,spray,$(PY) person/things.py spray)
$(P)/shirtform.npz: person/things.py | $(P)/shape.npy
	$(call run,shirtform,$(PY) person/things.py shirt)
$(P)/shirtsim.npz: person/shirtsim.py $(P)/shirtform.npz
	$(call run,shirtsim,blender -b --factory-startup -t 8 --python-exit-code 3 -P person/shirtsim.py)
$(P)/shirt.npz: person/collar.py $(P)/shirtsim.npz
	$(call run,collar,$(PY) person/collar.py)
$(P)/tex/face_colour.png: person/tex.py $(P)/beads.npz
	$(call run,tex,$(PY) person/tex.py 4096)
$(HAIR:%=$(P)/hair_%.npz): $(P)/hair_%.npz: person/hair.py person/hair_open.py $(P)/shape.npy
	$(call run,hair_$*,$(PY) person/hair.py $*)

# --- the cheek from close by
$(S)/plan.json: skin/make.py $(P)/cheek.npz
	$(call run,skin,$(PY) skin/make.py)

# --- the cell: true molecules (downloads what it needs), and the large soft bodies
$(C)/mt.npz $(C)/actin.npz $(C)/npc.npz $(C)/ribo.npz $(C)/cage.npz: $(C)/%.npz: cell/mol.py | ref/pdb
	$(call run,cell_$*,$(PY) cell/mol.py $*)
$(C)/c9.npz: cell/mol.py | ref/pdb
	$(call run,cell_crowd,bash -c "$(PY) cell/mol.py crowd && ls $(CROWD:%=$(C)/%.npz)")
$(C)/mito0_in.npz: cell/big.py
	$(call run,cell_mito,$(PY) cell/big.py mito)
$(C)/er_ribo.npz: cell/big.py
	$(call run,cell_er,$(PY) cell/big.py er)
$(C)/wall_ribo.npz: cell/big.py
	$(call run,cell_wall,$(PY) cell/big.py wall)

# --- the DNA
$(D)/helix.npy: dna/make.py | ref/pdb
	$(call run,dna_helix,$(PY) dna/make.py helix)
$(D)/spool_a.npz: dna/make.py | ref/pdb
	$(call run,dna_spool,$(PY) dna/make.py spool)
$(D)/hero_atoms.npz: dna/make.py $(D)/helix.npy
	$(call run,dna_hero,$(PY) dna/make.py hero)
$(D)/water.npz: dna/make.py $(D)/helix.npy
	$(call run,dna_bits,$(PY) dna/make.py bits)
