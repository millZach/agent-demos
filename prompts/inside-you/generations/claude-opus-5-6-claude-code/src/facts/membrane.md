# Fact sheet: patch of the outer membrane of a Purkinje neuron, 60 x 60 nm

Scale of the model: 1 unit = 100 nm, z points out of the cell. "Opened" = the page or entry was opened on 2026-12-24.

| What | Value used | Source | Note |
|---|---|---|---|
| Thickness between the phosphates of the two layers | 4.06 nm | [I17] table 1, brain membrane | |
| Area per lipid (all lipids, cholesterol included) | outer 0.460 nm2, inner 0.485 nm2 | [I17] table 1 | 6,059 outer and 5,580 inner lipids drawn; measured in the model, proteins left out: 0.415 and 0.448 nm2, so about 8 to 10 % tighter than the source |
| Cholesterol | 44.5 % of all lipids, outer 51 : inner 49 | [I17] | older measurements give over 85 % in the inner layer [W11]. UNSURE |
| Who sits where | outer: PC, sphingomyelin, sugar lipids; inner: PE, PS, PI and PIP | [W11], [I17] | |
| Shares within a layer, without cholesterol | outer PC 45, SM 25, PE 20, sugar lipid 10; inner PE 42, PS 25, PC 22, PI/PIP 11 (%) | the order follows [I17] and [W11] | exact numbers UNSURE (their table S1 was not opened) |
| Order | tails disordered, more so inside (31 % difference) | [I17] | no grid |
| Sideways speed of lipids | 1.6 (outer) and 2.8 (inner) x 10^-7 cm2/s in the model | [I17] table 1 | the paper says simulated speeds run high |
| Flip of cholesterol between layers | 2.8 to 7.7 million per second in the model | [I17] table 1 | UNSURE in real cells |
| Glutamate transporter EAAT4 | 1800 per um2 = 600 trimers per um2, so 2 trimers on this patch; 6 drawn, SIMPLIFIED | [D98] | |
| Share of area taken by proteins | 21 to 23 % drawn | counted from the model | no value for Purkinje membrane opened: UNSURE |
| Other proteins | sodium channel 1, calcium channel 1, BK 1, pump 8 (4 in each pose), AMPA receptor 1, GABA-A receptor 3, mGluR1 1, calcium pump 5; chosen to show the kinds | | numbers per area not to scale: SIMPLIFIED |
| Spectrin | tetramer spans about 180 to 190 nm between actin rings; beta-III spectrin in dendrites | search results on Xu 2013 and Han 2017, not opened | only strands passing through the patch |
| Actin filament | 7 nm thick | PDB 6BNO | |
| Total thickness with proteins | 7.5 nm | | UNSURE |

## Proteins (Protein Data Bank; position in the membrane from the OPM database, https://opm.phar.umich.edu)
| In the model | Entry | Credit | Note |
|---|---|---|---|
| Sodium channel Nav1.6 with beta-1 and beta-2, the main type of Purkinje cells | 8GZ1 | Nat Commun 2023, 10.1038/s41467-023-36766-9 | closed or inactivated pose only. SIMPLIFIED: no second pose |
| Calcium channel Cav2.1 (P type) with alpha2delta and beta | 8X90 | Cell Res 2024, 10.1038/s41422-024-00940-5 | placed by laying it over 7VFS (Cav2.2). One pose only, SIMPLIFIED |
| Potassium channel BK (Slo1), open with calcium | 6V38 | eLife 2019, 10.7554/eLife.51409 | open pose |
| The same, closed without calcium | 6V3G | eLife 2019, 10.7554/eLife.51409 | closed pose |
| Sodium-potassium pump alpha-3 beta-1, sodium side | 7E1Z | Nat Commun 2022, 10.1038/s41467-022-31602-y | pose 1 |
| The same, potassium side | 7E20 | Nat Commun 2022, 10.1038/s41467-022-31602-y | pose 2 |
| AMPA receptor GluA2 with TARP gamma-2, open | 5WEO | Nature 2017, 10.1038/nature23479 | open pose |
| AMPA receptor GluA2 with GSG1L, closed | 5WEK | Nature 2017, 10.1038/nature23479 | closed pose; helper protein differs, SIMPLIFIED |
| Glutamate transporter | 8CTC | Nat Commun 2023, 10.1038/s41467-023-38120-5 | human EAAT3 stands in for EAAT4, SIMPLIFIED |
| GABA-A receptor alpha-1 beta-3 gamma-2 | 6HUO | Nature 2019, 10.1038/s41586-018-0832-5 | the helper antibody is removed |
| Calcium pump PMCA1 with neuroplastin | 6A69 | Nat Commun 2018, 10.1038/s41467-018-06075-7 | stands in for PMCA2, the main type of Purkinje cells; the number is UNSURE |
| Glutamate receptor mGluR1 | 7DGE | Protein Cell 2021, 10.1007/s13238-020-00808-5 | |
| Spectrin, three repeats | 1U4Q | J Mol Biol 2004, 10.1016/j.jmb.2004.09.019 | chicken alpha spectrin |
| Actin filament | 6BNO | eLife 2017, 10.7554/eLife.31125 | |
| Proteins of the cytosol | 1XFB (aldolase C), 2G9B (calbindin) | Protein Sci 2004; NSMB 2006 | stand in for all others, SIMPLIFIED |

Sugar chains stand where the entries show the first sugar on the protein; their branches are modelled (9 to 15 sugars, about 3 nm). SIMPLIFIED.

## Sources
- [I17] Ingolfsson et al. 2017, Biophys J 113:2271, Computational lipidomics of the neuronal plasma membrane. https://pmc.ncbi.nlm.nih.gov/articles/PMC5700369/ (opened, computer model)
- [W11] Wood et al. 2011, brain membrane cholesterol domains and asymmetry. https://pmc.ncbi.nlm.nih.gov/articles/PMC3058952/ (opened)
- [D98] Dehnes et al. 1998, J Neurosci 18:3606. https://pmc.ncbi.nlm.nih.gov/articles/PMC6793133/ (opened)
- Entries: https://www.rcsb.org/structure/8GZ1 and so on (titles and credits read from the RCSB data service)
