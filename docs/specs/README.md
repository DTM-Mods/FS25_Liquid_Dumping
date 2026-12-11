# Specs

What Liquid Dumping must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**DRAIN-012**~~ Retired in 1.1.0.0, replaced by DRAIN-033.`); its number is never used
again.

| File | Area | IDs |
|------|------|-----|
| [drain.md](drain.md) | The drain placeable: shop, placing, which liquids it takes, unloading into it | `DRAIN-` |
| [package.md](package.md) | modDesc, shipped files, texts | `PKG-` |

Items marked `[open]` are not decided yet and must be settled before the code is written.

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, gray; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
