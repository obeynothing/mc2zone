<div align="center">

<img src="assets/banner.svg" alt="mc2zone Banner" width="100%" />

# mc2zone

**Convert Minecraft Java Edition worlds (1.2.1 – 1.21+) into optimized `.glb` custom maps for *The Zone FPV Simulator*.**

[![Version](https://img.shields.io/badge/release-v1.1.0-3ba55d?style=for-the-badge)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.8%2B-38bdf8?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-52c478?style=for-the-badge)](#english)
[![Minecraft](https://img.shields.io/badge/Minecraft%20Java-1.2.1%20–%201.21%2B-6ab54c?style=for-the-badge)](#english)
[![Output](https://img.shields.io/badge/output-glTF%202.0%20(.glb)-a855f7?style=for-the-badge)](#loading-in-the-zone-fpv)
[![License](https://img.shields.io/badge/license-MIT-94a3b8?style=for-the-badge)](LICENSE)

[🇬🇧 **English Documentation**](#english) &nbsp;•&nbsp; [🇩🇪 **Deutsche Dokumentation**](#deutsch) &nbsp;•&nbsp; [📜 **Changelog**](CHANGELOG.md)

</div>

---

<div align="center">
  <img src="assets/gui_preview.svg" alt="mc2zone Studio GUI with Top-Down Map Preview" width="95%" />
  <br/>
  <sub><i>Dark-mode studio UI with interactive Top-Down Map Preview, free rectangular &amp; round selection, and one-click The Zone output</i></sub>
</div>

<br/>

<div align="center">
  <img src="assets/workflow.svg" alt="mc2zone Conversion Pipeline" width="95%" />
</div>

---

<a name="english"></a>
## 🇬🇧 English

**mc2zone** reads Anvil (`.mca`) regions directly from any **Minecraft Java Edition** save (**1.2.1 through 1.21+**, supporting both pre-1.13 legacy numeric IDs / Forge `FML` registries in e.g. 1.7.10–1.12.2 and modern 1.13–1.21+ worlds), lets you frame your flight arena visually on an interactive **Top-Down Map Preview**, and exports a single self-contained `.glb` (glTF 2.0 Binary) file ready for **The Zone FPV Simulator**.

Zero external packages (`pip install` not required) — built entirely with the **Python 3.8+ standard library** (`tkinter` included in standard Windows/macOS Python installers).

### Key Features

| Feature | Details |
| :--- | :--- |
| **Interactive Top-Down Map Preview** | Two-pass progressive terrain renderer with elevation shading, coordinate grid, scale bar, live cursor readout (`X / Z / Y`), player marker, and automatic Nether roof peeling. |
| **Free Area & Shape Selection** | Select any **rectangle** (`Radius X × Z`) or **round / elliptical** arena with 8 interactive drag handles, center move crosshair, and optional `1:1` lock (`Shift` or checkbox). |
| **Optional 3D Block Details** | True 3D geometry for **stairs** (with automatic inner/outer corners in 1.12 & 1.13+), **top/bottom slabs**, connecting **fences**, **walls**, and **closed fence gates** (open gates remain flyable). |
| **Biome-Tinted Original Textures** | Reads block textures directly from modern (`1.13+`) and legacy (`1.6–1.12`) Minecraft `.jar` files and bakes biome colors into grass tops & foliage PNGs so Godot renders lush green terrain instead of grayscale masks. |
| **Greedy Meshing & Godot Safe** | Culls hidden interior faces, merges flat coplanar regions, leaves doors/plants/glass panes passable for FPV lines, and splits meshes at 200 primitives (`<= 256` Godot `MAX_MESH_SURFACES`). |
| **Bilingual Studio UI (`DE \| EN`)** | Auto-detects Windows/Linux/macOS locale with live `DE \| EN` switching and pre-export world/folder validation. |

---

### Quick Start

1. **Launch:** Double-click [`mc2zone_starten.bat`](mc2zone_starten.bat) on Windows (handles UNC network shares and searches common Python install paths), or run:
   ```bash
   python mc2zone.py
   ```
2. **Pick your world:** Select a Minecraft Java save folder (e.g. `%APPDATA%\.minecraft\saves\<MyWorld>`).
3. **Frame your flight area** directly on the **Top-Down Map Preview**:

| Mouse / Key Action | Effect |
| :--- | :--- |
| **Left drag** (empty canvas) | Draw a new selection area (`Shift` locks `1:1`) |
| **Left drag** (8 square handles / edges) | Resize width & depth independently (`Shift` locks `1:1`) |
| **Left drag** (center crosshair) | Move selection center |
| **Right / Middle drag** | Pan the preview map |
| **Mouse wheel** | Zoom smoothly toward cursor |

4. **Export:** Click **The Zone…** (recommended) or **…**, choose options, and click **Create Map**.

<a name="loading-in-the-zone-fpv"></a>
> [!IMPORTANT]
> **Loading in The Zone FPV:** Save your `.glb` file inside your *The Zone FPV* installation under:
> ```text
> custom_maps\<MapName>\<MapName>.glb
> ```
> The **folder name** and the **`.glb` filename** **must match identically** (e.g. `custom_maps\MyArena\MyArena.glb`), otherwise The Zone loads an empty map. Using the **The Zone…** button sets this structure up automatically.

---

### Command Line Interface (CLI)

Pass arguments to [`mc2zone.py`](mc2zone.py) for headless batch exports or automation:

```bash
# 1) Rectangular export around the player position with original .jar textures
python mc2zone.py "C:\Users\You\AppData\Roaming\.minecraft\saves\MyWorld" -o MyWorld.glb --radius 128 --jar auto

# 2) Elliptical FPV arena with 3D stairs, slabs, fences & walls
python mc2zone.py "C:\...\saves\MyWorld" -o arena.glb --center 0 0 --radius 140 --radius-z 90 --shape round --detailed-blocks --lang en

# 3) Exact bounding box, vertical slice (Y), and half scale (0.5 m/block)
python mc2zone.py "C:\...\saves\MyWorld" -o canyon.glb --box -120 -80 120 80 --ymin 48 --ymax 160 --scale 0.5

# 4) Nether export (auto-peels bedrock ceiling unless --ymax is fixed)
python mc2zone.py "C:\...\saves\MyWorld" -o nether.glb --dim nether --radius 96 --no-water
```

<details>
<summary><strong>Full CLI Reference (all flags)</strong></summary>

| Argument | Description |
| :--- | :--- |
| `world` | Path to Minecraft Java world folder (containing `level.dat`) |
| `-o`, `--out` | Output `.glb` file path *(required)* |
| `--center X Z` | Center block coordinates (defaults to player position or `0 0`) |
| `--radius N` | X radius in blocks, or both X & Z if `--radius-z` is omitted (default: `96`) |
| `--radius-z N` | Separate Z radius for non-square areas |
| `--box X1 Z1 X2 Z2` | Explicit bounding box instead of `--center` / `--radius` |
| `--shape {rect,round}` | Export shape: `rect` (rectangle) or `round` (circle / ellipse) |
| `--detailed-blocks` | Export 3D stairs, slabs, fences, walls & closed fence gates |
| `--ymin N` / `--ymax N` | Override automatic heightmap Y range |
| `--dim {overworld,nether,end}` | Dimension to read (default: `overworld`) |
| `--scale F` | Meters per Minecraft block (default: `1.0`) |
| `--no-water` | Omit water blocks |
| `--jar PATH` | Path to Minecraft client `.jar`, or `auto` to auto-detect |
| `--lang {de,en}` | Console log language (`de` or `en`) |
| `--version` | Show mc2zone version and exit |

</details>

<details>
<summary><strong>Troubleshooting &amp; FAQ</strong></summary>

- **The map loads empty in The Zone FPV:**
  Check that your file sits in `custom_maps\<MapName>\<MapName>.glb` with identical folder and file names (no extra `.glb` mismatch, not directly in `custom_maps\`).
- **`python` not found when opening `mc2zone_starten.bat`:**
  Install Python 3.8+ from [python.org](https://www.python.org/downloads/) (check *"Add python.exe to PATH"* and keep *tcl/tk* enabled).
- **Large areas / performance tips:**
  Radii up to `~200–300` blocks (`400 × 400` to `600 × 600` m) give the best frame rates and fastest loading in Godot. If `--scale 0.5` is used, twice as many blocks fit into the same physical arena size.
- **Nether exports look dark / roof blocks everything:**
  Leave `ymin` and `ymax` on `auto` (in CLI: omit `--ymax`) so mc2zone automatically peels off the Nether bedrock ceiling above open air.

</details>

---

<a name="deutsch"></a>
## 🇩🇪 Deutsch

**mc2zone** liest Anvil-Regionen (`.mca`) direkt aus beliebigen **Minecraft Java Edition** Welten (**1.2.1 bis 1.21+** – sowohl das klassische Block-ID-Format vor 1.13 z. B. für 1.7.10–1.12.2 inkl. Forge-`FML`-IDs als auch moderne Welten ab 1.13), zeigt den gewünschten Ausschnitt in einer interaktiven **Top-Down-Vorschau** und exportiert eine fertig optimierte `.glb`-Datei (glTF 2.0 Binary) für **The Zone FPV Simulator**.

Keine externen Pakete (`pip install` unnötig) – läuft komplett mit der **Python 3.8+ Standardbibliothek** (`tkinter`).

### Funktionen

| Funktion | Details |
| :--- | :--- |
| **Interaktive Top-Down-Vorschau** | Zweistufig gerenderte Weltkarte mit Höhen-Schattierung, Koordinatengitter, Maßstab, Live-Cursor-Anzeige (`X / Z / Y`), Spielermarker und automatischer Nether-Decken-Abblendung. |
| **Freie Formen & Maße** | Beliebige **Rechtecke** (`Radius X × Z`) oder **runde / elliptische** Flugarenen per Maus aufziehen, an 8 Griffpunkten anpassen oder mit `1:1` (`Shift` / Haken) quadratisch/kreisrund sperren. |
| **Wählbare 3D-Blockdetails** | Auf Wunsch echte 3D-Geometrie für **Treppen** (inkl. Innen-/Außenecken in 1.12 und 1.13+), **Stufen** (oben/unten), verbindende **Zäune**, **Mauern** und **geschlossene Zauntore** (offene Tore bleiben durchfliegbar). |
| **Original-Texturen mit Biom-Färbung** | Extrahiert Blocktexturen aus modernen (`1.13+`) und älteren (`1.6–1.12`) Minecraft-`.jar`-Dateien und färbt Gras-Oberseiten sowie Laub direkt in die PNG-Texturen ein (kein graues Gras in The Zone). |
| **Greedy-Meshing & Godot-kompatibel** | Entfernt unsichtbare Innenflächen, fasst glatte Flächen zusammen, lässt Türen/Pflanzen/Glasscheiben frei und teilt Meshes automatisch bei 200 Teilflächen (unter Godots `256`-Limit). |
| **Zweisprachig (`DE \| EN`)** | Automatische Spracherkennung mit Live-Umschalter im Header und Vorabprüfung des Welt- sowie Zielordners. |

---

### Schnellstart

1. **Starten:** Unter Windows [`mc2zone_starten.bat`](mc2zone_starten.bat) doppelklicken (findet Python auch bei fehlendem `PATH` und unterstützt UNC-Netzwerkpfade) oder im Terminal:
   ```bash
   python mc2zone.py
   ```
2. **Welt wählen:** Minecraft-Weltordner auswählen (z. B. `%APPDATA%\.minecraft\saves\<Welt>`).
3. **Bereich auf der Vorschaukarte festlegen:**

| Maus / Taste | Funktion |
| :--- | :--- |
| **Links ziehen** (freie Fläche) | Neuen Bereich aufziehen (`Shift` = `1:1` Quadrat/Kreis) |
| **Links ziehen** (8 Griffe / Kanten) | Breite und Länge getrennt anpassen (`Shift` = `1:1`) |
| **Links ziehen** (Mittelkreuz) | Mittelpunkt verschieben |
| **Rechts / Mitte ziehen** | Kartenausschnitt verschieben |
| **Mausrad** | Zum Mauszeiger zoomen |

4. **Exportieren:** Über **„The Zone…“** (empfohlen) oder **„…“** den Speicherort wählen und auf **Map erstellen** klicken.

> [!IMPORTANT]
> **In The Zone FPV laden:** Speichere die fertige `.glb`-Datei im Installationsordner von *The Zone FPV* unter:
> ```text
> custom_maps\<Name>\<Name>.glb
> ```
> **Ordnername** und **`.glb`-Dateiname** müssen **exakt identisch** sein (z. B. `custom_maps\MeineArena\MeineArena.glb`), sonst bleibt die Map im Spiel leer. Der Button **„The Zone…“** legt diese Struktur automatisch korrekt an.

---

### Kommandozeile (CLI)

[`mc2zone.py`](mc2zone.py) lässt sich auch direkt ohne GUI für Skripte oder Batch-Exporte nutzen:

```bash
# 1) Rechteck rund um den Spieler mit Original-Texturen aus der Minecraft-.jar
python mc2zone.py "C:\...\saves\MeineWelt" -o MeineWelt.glb --radius 128 --jar auto

# 2) Runde/elliptische Arena mit 3D-Treppen, Stufen, Zäunen & Mauern
python mc2zone.py "C:\...\saves\MeineWelt" -o arena.glb --center 0 0 --radius 140 --radius-z 90 --shape round --detailed-blocks

# 3) Exakte Box mit eigenem Höhenbereich (Y) und halbem Maßstab (0.5 m/Block)
python mc2zone.py "C:\...\saves\MeineWelt" -o schlucht.glb --box -120 -80 120 80 --ymin 48 --ymax 160 --scale 0.5
```

<details>
<summary><strong>Alle CLI-Parameter im Überblick</strong></summary>

| Parameter | Bedeutung |
| :--- | :--- |
| `world` | Pfad zum Minecraft-Weltordner (mit `level.dat`) |
| `-o`, `--out` | Ausgabepfad für die `.glb`-Datei *(Pflichtfeld)* |
| `--center X Z` | Mittelpunkt (Standard: Spielerposition oder `0 0`) |
| `--radius N` | Radius in X (und Z, falls `--radius-z` fehlt; Standard: `96`) |
| `--radius-z N` | Eigener Z-Radius für nicht-quadratische Bereiche |
| `--box X1 Z1 X2 Z2` | Feste Block-Grenzen statt `--center` / `--radius` |
| `--shape {rect,round}` | Auswahlform: `rect` (Rechteck) oder `round` (Kreis / Ellipse) |
| `--detailed-blocks` | 3D-Treppen, Stufen, Zäune, Mauern & geschlossene Zauntore exportieren |
| `--ymin N` / `--ymax N` | Automatischen Höhenbereich überschreiben |
| `--dim {overworld,nether,end}` | Dimension (`overworld`, `nether` oder `end`) |
| `--scale F` | Meter pro Block (Standard: `1.0`) |
| `--no-water` | Wasserblöcke weglassen |
| `--jar PFAD` | Pfad zur Minecraft-`.jar` oder `auto` für automatische Suche |
| `--lang {de,en}` | Sprache für Log-Ausgaben |
| `--version` | Version anzeigen |

</details>

<details>
<summary><strong>Hilfe &amp; häufige Fragen (FAQ)</strong></summary>

- **Die Map ist im Spiel leer:**
  Prüfe, ob die Datei unter `custom_maps\<Name>\<Name>.glb` liegt und Ordnername sowie Dateiname identisch sind (ohne `custom_maps\<Name>\...` lädt The Zone keine Kollisionen/Meshes).
- **„Der Befehl python konnte nicht gefunden werden“:**
  Installiere Python 3.8+ von [python.org](https://www.python.org/downloads/) (Option *„Add python.exe to PATH“* und *tcl/tk* aktiv lassen). [`mc2zone_starten.bat`](mc2zone_starten.bat) sucht Python zusätzlich selbst in den Standardpfaden.
- **Performance bei großen Karten:**
  Radien bis ca. `200–300` Blöcke bieten in *The Zone* die beste Bildrate. Über `--scale 0.5` passen doppelt so viele Blöcke auf dieselbe Flugfläche.

</details>

---

## License / Lizenz

Distributed under the [MIT License](LICENSE).
