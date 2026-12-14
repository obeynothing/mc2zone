# Changelog

All notable changes to **mc2zone** are documented in this file.

## [1.1.0] - 2026-12-14

### Added
- **Interactive Top-Down Map Preview:** Progressive two-pass terrain preview with height shading, coordinate grid, scale bar, cursor readout (`X / Z / Y`), player marker, and Nether ceiling auto-peeling.
- **Free Rectangular & Round / Elliptical Selection:** Independent `Radius X × Z` selection with 8 interactive canvas drag handles, center move crosshair, and optional `1:1` lock (`Shift` or checkbox).
- **Optional 3D Block Details (`--detailed-blocks`):** True 3D geometry for stairs (including automatic inner/outer corners in Minecraft 1.12 and 1.13+), top/bottom slabs, connecting fences, walls, and closed fence gates (open gates remain flyable).
- **Baked PNG Biome Tinting:** Pure-Python PNG decoder/encoder (`tint_png`) bakes green biome tints into `grass_block_top` and foliage textures so grass renders green instead of grayscale in Godot / The Zone.
- **Pre-1.13 `.jar` Texture Fallback (`TextureSource`):** Supports `assets/minecraft/textures/blocks/` and legacy texture filenames from older Minecraft 1.6–1.12.2 client `.jar` archives alongside 1.13+ packs.
- **Bilingual UI & CLI (`DE | EN`):** Automatic OS language detection with instant `DE | EN` toggle in the GUI header and `--lang` flag in CLI.
- **Pre-Export Path Validation & Auto-Detection:** Validates Minecraft world folders (`level.dat` / `region`) and verifies The Zone's `custom_maps/<Name>/<Name>.glb` naming convention before export.

### Fixed
- **Full Viewport Preview Loading:** Fixed premature tile cache eviction (`_trim_cache`) that dropped chunks from wide views before assembling the final preview image.
- **Smooth Window Resizing During Export:** Added cooperative GIL yields in export loops, debounced `<Configure>` overlay redraws, and time-budgeted/coalesced UI queue polling so resizing the window while creating a map stays responsive.
- **Windows Launcher (`mc2zone_starten.bat`):** Searches common Windows Python install paths and handles UNC network shares via `pushd "%~dp0"`.

## [1.0.0] - 2026-12-13

### Added
- Initial pure-Python 3.8+ standard-library converter from Minecraft Java Edition (1.2.1–1.21+ all Anvil `.mca` worlds: pre-1.13 numeric block IDs + Forge `FML` IDs & 1.13+ block palettes) to optimized glTF 2.0 Binary (`.glb`) maps for **The Zone FPV Simulator**.
- Hidden-face culling, greedy meshing, and automatic mesh splitting at 200 primitives per mesh to stay within Godot's `MAX_MESH_SURFACES` (256) limit.
- Desktop GUI (`tkinter`) and headless CLI.
