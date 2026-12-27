# R17-X (Raven)

**Group 04 · Indoor glider · December 2026**

## From R4 to R17-X

For a month, we kept coming back to the same question. How much of the performance we saw in simulation could we keep in a glider we could actually build?

An 840 mm wing had to fit inside the transport box with the aircraft assembled. A removable hatch would have made it easier to adjust the ballast, but cutting into the fuselage would have weakened it. We kept the cover in one piece and changed the assembly sequence instead. Now we weigh, trim and secure the ballast before sealing the bay.

That was one of countless iterations between R4 and R17-X. Each setback forced us to look again at what we could trade away and what we needed to protect. **Raven has finally passed our design checks, and we’re preparing for our first production run.**

> 渡鸦号 · 从 R4 到 R17-X，这一个月里，我们经历了无数次迭代，在一次次妥协与受阻中寻找答案。如今，渡鸦号终于通过设计检验，进入投产准备阶段。

[Open the design review](Project/output/R17X_BayReview_20261227/README.md) · [SOLIDWORKS assembly folder](Project/output/R17X_BayReview_20261227/cad/A/SW) · [Full STEP](Project/output/R17X_BayReview_20261227/cad/A/R17_FINAL.step) · [Geometry and flight report](Project/output/R17X_Verification/outputs/R17X_Raven_Verification.pdf)

![Raven assembly in four views](Project/output/R17X_BayReview_20261227/cad/A/preview/preview.png)

**Build status.** The archived R4.1 review still marks manufacturing as **HOLD** pending physical checks of ballast fit and the sealing process. The flight results below are numerical predictions. Flight testing remains ahead of us.

## Start with the current aircraft

Download the complete repository or clone it to a short Windows path. Open **R17_FINAL.SLDASM** in [cad/A/SW](Project/output/R17X_BayReview_20261227/cad/A/SW) with its 81 parts and R17.sldmat together. Use a clean SOLIDWORKS session to avoid loading same-named components from older builds. The original review used SOLIDWORKS 2026.

| Engineering question | Evidence and source |
| --- | --- |
| How is the airframe put together? | [Assembly and section drawings](Project/output/R17X_BayReview_20261227/drawings/R17X_Bay_A.pdf) · [Body STEP](Project/output/R17X_BayReview_20261227/cad/A/R17_Body.step) · [CAD audit in C#](Project/output/R17X_BayReview_20261227/cad/Verify.cs) |
| Where does the ballast fit? | [Clearance and loads](Project/output/R17X_BayReview_20261227/analysis/structure.md) · [Geometry checks](Project/output/R17X_BayReview_20261227/analysis/geom.py) · [Box fit study](Project/output/R17_fit) |
| How are mass, CG and inertia calculated? | [Mass ledger and field procedure](Project/output/R17X_BayReview_20261227/mass/README.md) · [Independent tensor check](Project/output/R17X_BayReview_20261227/mass/check_ledger.py) |
| How sensitive are range predictions to the flight model? | [Flight analysis](Project/output/R17X_BayReview_20261227/flight/flight_review.md) · [Raven and F5 comparison, 2,820 paired rows](Project/output/Raven_F5_Model_Comparison/README.md) · [Earlier independent check](Project/output/my_check/recheck.py) |
| Which inputs support the analysis? | [Archived SU2, VSPAERO and flight inputs](Project/output/R17X_BayReview_20261227/inputs/output) · [Input hashes](Project/output/R17X_BayReview_20261227/input_fingerprints.csv) |
| How would the stock be cut? | [Nesting source](Project/output/R17X_BayReview_20261227/manufacture/nest.py) · [Sheet layouts](Project/output/R17X_BayReview_20261227/manufacture/layout.pdf) · [1:1 DXFs](Project/output/R17X_BayReview_20261227/drawings) |

## Verify an unmodified checkout

Run from the repository root in a fresh working copy. The first two checks use the Python standard library. The last check uses NumPy, pandas, PyMuPDF and ezdxf and regenerates validation.json. It checks stored evidence without opening SOLIDWORKS or running CFD.

~~~powershell
python -B verify_archive.py
Set-Location Project/output/R17X_BayReview_20261227
python -B mass/check_ledger.py
python -B validate.py
~~~

The [replay guide](Project/output/R17X_BayReview_20261227/REPLAY.md) lists the separate geometry and flight environments. For the paired comparison, set `$env:BAY` to the absolute path of the BayReview directory. Follow [the comparison guide](Project/output/Raven_F5_Model_Comparison/README.md) in a disposable copy. The additional g3 scripts and [benchmark](Project/output/R17_Raven_Reconcile_20261226_221500) are exploratory studies, separate from the internal F5 comparison.

## Version history and limits

- [R16-F5 baseline](Project/output/R16F5_FINAL) and [development files](Project/output/R16F5_WORK) preserve the preceding design and automation. [Earlier releases](Project/output), [AG03 V3](Project/AG03_V3), [early CAD](Project/ASTRA_SW_Rebuild), [airfoils](Project/Airfoil) and the [VSP6 ranking](Project/VSP6/rank) document the design history. The two AG03 assemblies at the repository root are historical variants. Use each revision's own component folder.
- [Engineering figures](Group04_PDR/work) include scripts with anonymous labels in place of team names. Historical scripts can contain absolute Windows paths, unavailable inputs or cleanup commands. Inspect them and redirect outputs before running. Keep historical CAD builders under inputs for reference only.
- The original review recorded a change in the source assembly during Pack and Go. The [post-pack snapshot](Project/output/R17X_BayReview_20261227/cad/R41_source_after_pack.zip), [change record](Project/output/R17X_BayReview_20261227/cad/source_delta.csv) and [main reopen log](Project/output/R17X_BayReview_20261227/cad/A/reopen.log) preserve the available evidence. The pre-pack assembly bytes were unavailable. A secondary reopen after export was incomplete.
- This archive omits course handouts, personal records, application binaries, caches and redundant exports. Two course PDFs named in the original BayReview SHA256SUMS.txt are intentionally absent. Restore authorized local copies under manufacture/Materials to rerun the material sourcing step. The repository's [SHA-256 manifest](ARCHIVE.sha256) covers the files actually packaged, excluding the manifest itself.
