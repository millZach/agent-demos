# Mitochondrion of a Purkinje neuron: facts and choices

1 unit = 100 nm. "Opened" says how much of the source was read on 2026-12-24: **full** text or **abstract**. Nothing below comes from a source that was not opened, except where it says UNSURE.

## Shape and size

| What | Source value | Built | Source |
|---|---|---|---|
| Tube diameter | 100 to 500 nm in neurons | 450 nm, 300 nm at the constriction, branch 330 nm | [Fischer 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6160218/) full |
| Shape in Purkinje cells | networks ("meshes"), largest in the dendrites: 10 +- 12 um3, cell body 6 +- 6 um3 | a 2.1 um piece, gently bent, one constriction, one side branch; 0.35 um3 | [Meshed neuronal mitochondrial networks 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC9932543/) abstract |
| Outer membrane | about 7 nm | 7.0 nm | [Perkins 1997](https://doi.org/10.1006/jsbi.1997.3885) abstract, neurons of chick and rat |
| Inner membrane | about 7 nm | 7.0 nm (median 7.1, 98 % between 6.7 and 8.7) | same |
| Both membranes with the gap | about 22 nm, so a gap of 8 nm | gap 8.0 nm (median 8.1, 90 % between 7.2 and 10.8) | same |

- SIMPLIFIED: one short closed piece with round ends. In a dendrite it would usually be longer.
- SIMPLIFIED: the 14 nm wide contact sites, where both membranes touch (Perkins 1997), and the "bridge" contacts ([Perkins 2001](https://doi.org/10.1002/jnr.10050), abstract) are not modelled.
- UNSURE: no source with diameters measured in Purkinje dendrites was found. The diameter is the upper range for neurons in general.
- The 7 nm include stain and proteins. Frozen, unstained membranes measure less. UNSURE by about 2 nm.
- A 20 nm gap is given for heart ([Kuehlbrandt 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4625866/), full). The neuron value was used.

## Cristae

| What | Source value | Built | Source |
|---|---|---|---|
| Form in brain | most have flat and tubular parts, tubes near the edge, flat sheets in the middle; joined by narrow, sometimes long tubes; all-tubular ones uncommon, all-flat ones rare | 69 separate cristae, mostly flat sheets, each joined by round tubes | [Perkins 2001](https://doi.org/10.1002/jnr.10050) abstract |
| Junctions | only narrow tubular openings | 196 tubes, inside 12 to 20 nm wide | [Perkins 1997](https://doi.org/10.1006/jsbi.1997.3885) abstract |
| Junction width | about 25 nm in heart and liver | outside 26 to 34 nm, membrane included | [Kuehlbrandt 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4625866/) full |
| Curve of the edge | outer radius 17 nm | 15.6 nm at the matrix face | [Strauss 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2323265/) abstract |
| Amount | crista area is large against outer membrane area where demand is high | inner membrane 3.2 times the outer (10.8 against 3.4 um2) | [Perkins 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2829299/) abstract, direction only |

- UNSURE: thickness of the crista space (10 nm inside, 24 nm with both membranes) and the distance from sheet to sheet (41 to 51 nm). Set so that a section looks like published micrographs of nerve cells; no number was found in an opened source.

## Proteins

| What | Built | Source |
|---|---|---|
| ATP synthase: in dimers, in long rows, only on the sharply curved crista edges | 3,744 dimers in rows on the edges | [Davies 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3161574/), [Strauss 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2323265/) abstracts |
| Angle in the dimer 70 degrees or more | mean 93 degrees, follows the curve of the edge | Davies 2011 |
| Distance along the row varies; ribbons of up to 80 dimers | median 13.4 nm | Davies 2011, Strauss 2008. The spacing is my choice, UNSURE |
| Rotor: about 100 turns a second, 3 ATP per turn | separate mesh, turns about its own z axis; shown at 1 turn a second, 100 times slower | [Watt 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2947889/) abstract |
| Respiratory complexes on the flat sides | 1,500 joined complexes I, III and IV, 900 complex II | Davies 2011. Numbers UNSURE |
| Ribosomes sit on the inner membrane | 95, all on the membrane | [Englmeier 2017](https://doi.org/10.1016/j.str.2017.07.011) abstract. Number UNSURE |
| DNA: nucleoids about 100 nm wide, on average 1.4 DNA rings | 2 nucleoids, 93 x 80 x 76 nm, one strand of 4.4 um each | [Kukat 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3158146/) abstract |
| Granules of calcium and phosphate, 20 to 100 nm by cell type | 30, about 35 nm | [Wolf 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5703638/) full. Number UNSURE |
| Matrix protein up to 500 mg/ml | 75,000 separate molecules fill 9 % of the matrix volume | [Kuehlbrandt 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4625866/) full |
| Outer membrane pores and import channels | 12,000 VDAC in patches, 900 TOM | numbers UNSURE |

- SIMPLIFIED: 500 mg/ml would be about 37 % of the volume, four times what is drawn as separate molecules. The solid filling `mito.matrix` stands for the rest.
- SIMPLIFIED: one conformation per protein, no lipids as separate molecules, no transport through TOM, no MICOS or OPA1 at the junctions.
- SIMPLIFIED: the nucleoid strand is an open thread, not a closed ring, and its packing protein (TFAM) is drawn as plain lumps.
- SIMPLIFIED: respiratory complexes stand at random angles to each other.
- SIMPLIFIED, pictures only: 6,700 protein lumps rest on the outside of the outer membrane. They stand for the crowd of the cell fluid, are not in the browser files, and borrow the shapes of 1L1F and 2DFD.
- SIMPLIFIED, picture of the whole only: the outer membrane is drawn mostly clear, so that the cristae show through. The light bands are the real cristae of the model, measured 9 to 58 nm below the surface.

## Speeds

- Rotor: about 100 turns a second (Watt 2010).
- Mitochondria are carried actively into Purkinje dendrites ([Fukumitsu 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC6605316/), abstract). UNSURE: no speed measured in Purkinje dendrites was found, so none is given.

## Structures used (Protein Data Bank)

Surfaces are made from the atoms: smoothed to about 0.4 to 0.6 nm, then reduced. No finished models were used.

| Entry | What | Authors, year |
|---|---|---|
| [8H9S](https://www.rcsb.org/structure/8H9S) | human ATP synthase | Lai et al. 2023 |
| [5XTH](https://www.rcsb.org/structure/5XTH) | human respiratory supercomplex I1 III2 IV1 | Guo et al. 2017 |
| [8GS8](https://www.rcsb.org/structure/8GS8) | human respiratory complex II | Du et al. 2023 |
| [2JK4](https://www.rcsb.org/structure/2JK4) | human pore VDAC1 | Bayrhuber et al. 2008 |
| [7CK6](https://www.rcsb.org/structure/7CK6) | import channel TOM | Wang et al. 2020 |
| [3J9M](https://www.rcsb.org/structure/3J9M) | human mitochondrial ribosome | Amunts et al. 2015 |
| [4PJ1](https://www.rcsb.org/structure/4PJ1) | folding chamber HSP60 with HSP10 | Nisemblat et al. 2015 |
| [6CT0](https://www.rcsb.org/structure/6CT0) | core of the pyruvate dehydrogenase complex | Jiang et al. 2018 |
| [1L1F](https://www.rcsb.org/structure/1L1F) | glutamate dehydrogenase | Smith et al. 2002 |
| [5UPP](https://www.rcsb.org/structure/5UPP) | fumarase | Ajalla Aleixo et al. 2019 |
| [5UZR](https://www.rcsb.org/structure/5UZR) | citrate synthase | Schlachter et al. 2019 |
| [1B0J](https://www.rcsb.org/structure/1B0J) | aconitase | Lloyd et al. 1999 |
| [2DFD](https://www.rcsb.org/structure/2DFD) | malate dehydrogenase | Ugochukwu et al., to be published |
| [1HRC](https://www.rcsb.org/structure/1HRC) | cytochrome c, from horse | Bushnell et al. 1990 |

The nucleoid and the granule are made by script (`extras.py`), not from a structure.

## Colour

Things this small have no colour. Ivory, rose, amber, liver brown and grey are choices of this project.
