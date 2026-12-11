<p align="center">
  <a href="https://github.com/DTM-Mods"><img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/dtm-header.jpg" alt="DTM Mods by PropaineX & Fennell" width="100%"></a>
</p>

<h1 align="center">Liquid Dumping</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Farming%20Simulator-25-2E6B4F" alt="Farming Simulator 25">
  <a href="https://github.com/DTM-Mods/FS25_Liquid_Dumping/releases/latest"><img src="https://img.shields.io/github/v/release/DTM-Mods/FS25_Liquid_Dumping?label=version&color=D9A441" alt="Latest version"></a>
  <a href="https://github.com/DTM-Mods"><img src="https://img.shields.io/badge/DTM-Mods-143326" alt="DTM Mods"></a>
</p>

<p align="center">
  <b>A back-woods drain that takes any liquid, no questions asked. You pay the hush money.</b><br>
  <sub>by PropaineX</sub>
</p>

<p align="center">
  <a href="https://github.com/DTM-Mods/FS25_Liquid_Dumping/releases/latest"><img src="https://img.shields.io/badge/Download-latest%20release-D9A441?style=for-the-badge&logo=github&logoColor=143326&labelColor=E9C77A" alt="Download the latest release"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/features.jpg" alt="Features" width="100%">
</p>

- **Any liquid goes in**: a run-down pump station on a cracked concrete pad with three open manholes full of sewage. Drive through the lane beside the manholes and unload from a tanker, sprayer or trailer, with no limit. Liquids from other mods go in too.
- **Hush money**: a fixed fee per 1,000 liters, higher the nastier the stuff (Finances: Other). The farm that unloads pays.
- **F1 help**: drive up to the drain and press F1 to see what your load will cost.
- **Pump and gauge**: the pump hums and its pressure gauge needle rises while liquid is going in.
- **Multiplayer**: supported; the server charges the fee.

| Liquid | Per 1,000 L | Full 30,000 L tanker |
|---|---:|---:|
| Water | $10 | $300 |
| Slurry, digestate | $20 | $600 |
| Milk, goat milk, buffalo milk, grape juice | $30 | $900 |
| Sunflower, canola, olive and rice oil | $50 | $1,500 |
| Liquids from other mods | $50 | $1,500 |
| DEF, silage additive, liquid seed treatment | $80 | $2,400 |
| Liquid fertilizer | $100 | $3,000 |
| Herbicide, diesel | $150 | $4,500 |

Shop: Containers (Fillable tanks), $7,500, no upkeep.

<p align="center">
  <img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/installation.jpg" alt="Installation" width="100%">
</p>

Download `FS25_Liquid_Dumping.zip` from the [latest release](https://github.com/DTM-Mods/FS25_Liquid_Dumping/releases/latest) and put it in `Documents/My Games/FarmingSimulator2025/mods`, without unzipping or renaming it. In multiplayer, install it on the server **and** on every player's game, all on the same version.

See [PATCH_NOTES.md](PATCH_NOTES.md) for what changed in each version.

## Development

- Specs: [docs/specs/README.md](docs/specs/README.md) (DRAIN-, PKG- items). The code and tests name the IDs.
- Code: `scripts/LiquidDumping.lua` (liquid rule, fees, money type, F1 help), `scripts/PlaceableLiquidDrain.lua`
  (placeable specialization, unload target, hum, gauge needle).
- Placeable: `placeables/liquidDrain/liquidDrain.xml` and `.i3d`.
- Model (Blender 5.2, headless): `tools/blender/stage1_pump.py` -> `stage2_motor_shed.py` ->
  `stage3_pad_manholes.py` (`blender -b -P <script> -- <outdir> <tag>`; the pad's concrete is
  `tools/blender/pad_concrete.py`). Game model:
  `blender -b <outdir>/stage3_<tag>.blend -P tools/blender/export_i3d.py -- <mod dir> <work dir>`, then
  `python tools/write_mappings.py`. Icon and shop picture: `tools/blender/render_store.py`, then
  `python tools/make_icons.py <store_raw.png> <icon_raw.png>`. The renders and `.blend` files
  (`docs/previews/`) are not in git.
- Tests: `python tests/run_all.py` (Lua 5.1 through lupa).
- Reference photo: `Reference/` (modeling only; never shipped and not in git).

<p align="center">
  <img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/license.jpg" alt="License" width="100%">
</p>

MIT, see [LICENSE](LICENSE).

---

<p align="center">
  <a href="https://github.com/DTM-Mods"><img src="https://raw.githubusercontent.com/DTM-Mods/.github/main/assets/dtm-intro.gif" alt="DTM Mods by PropaineX & Fennell" width="420"></a><br>
  <sub>Part of <a href="https://github.com/DTM-Mods">DTM Mods</a> (Designed To Manage) by PropaineX & Fennell</sub><br><br>
  <a href="https://ko-fi.com/dtmmods"><img src="https://img.shields.io/badge/Ko--fi-support%20DTM%20Mods-1F4D3A?logo=kofi&logoColor=F4F1E8" alt="Support DTM Mods on Ko-fi"></a>
  <a href="https://www.paypal.com/donate/?business=dtmmods%40gmail.com&amp;no_recurring=0&amp;item_name=DTM+Mods&amp;currency_code=USD"><img src="https://img.shields.io/badge/PayPal-donate-1F4D3A?logo=paypal&logoColor=F4F1E8" alt="Donate to DTM Mods with PayPal"></a><br>
</p>
