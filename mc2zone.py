#!/usr/bin/env python3
"""
mc2zone - Minecraft (Java Edition) Welt -> .glb Map fuer "The Zone" FPV Simulator

Liest einen Ausschnitt einer Minecraft-Welt (Anvil .mca, Version 1.2.1 bis 1.21+,
inkl. altem Block-ID-Format vor 1.13 sowie modernem Format ab 1.13),
erzeugt daraus ein optimiertes Block-Mesh (nur sichtbare Flaechen, Greedy-Meshing)
und speichert es als glTF-Binary (.glb), das The Zone als Custom Map laden kann.

Keine externen Abhaengigkeiten - nur Python 3.8+ Standardbibliothek.

Start ohne Argumente -> GUI.  Mit Argumenten -> Kommandozeile (siehe --help).
"""
import os
import sys
import json
import gzip
import zlib
import math
import time
import locale
import struct
import hashlib
import zipfile
import argparse
import threading
import subprocess
from array import array
from collections import defaultdict

__version__ = '1.1.1'

# =============================================================================
# Uebersetzungen (DE / EN)
# =============================================================================


def detect_default_lang():
    """Erkennt Systemsprache: 'de' bei Deutsch, sonst 'en'."""
    if sys.platform == 'win32':
        try:
            import ctypes
            if (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 7:
                return 'de'
            return 'en'
        except Exception:
            pass
    for val in (os.environ.get('LANG', ''), os.environ.get('LC_ALL', ''), str(locale.getlocale()[0] or '')):
        if val.lower().startswith('de'):
            return 'de'
    return 'en'


TR = {
    'de': {
        'title': 'mc2zone – Minecraft → The Zone',
        'subtitle': '   Minecraft Java Welt (1.2 – 1.21+)  →  The Zone FPV Custom Map (.glb)',
        'sec_world': '1. Welt & Quelle',
        'lbl_world': 'Minecraft-Welt:',
        'lbl_dim': 'Dimension:',
        'no_world': 'Keine Welt gewählt',
        'regions_n': '%d Regionen',
        'sec_area': '2. Bereich & Maßstab',
        'lbl_shape': 'Form:',
        'shape_rect': 'Rechteck',
        'shape_round': 'Rund / Ellipse',
        'lock_11': '1:1 (Quadrat/Kreis)',
        'lbl_center': 'Mitte X / Z:',
        'btn_player': 'Spielerpos.',
        'btn_wmid': 'Welt-Mitte',
        'lbl_rad': 'Radius X / Z:',
        'size_info': 'Bereich: %.0f × %.0f m  (%d × %d Blöcke, %s, ~%d Chunks)',
        'lbl_ym': 'Höhe Y / Maßstab:',
        'lbl_scale': 'm/Block',
        'sec_look': '3. Darstellung & Texturen',
        'chk_water': 'Wasser übernehmen',
        'chk_tex': 'Original-Texturen aus .jar',
        'chk_detailed': 'Treppen, Stufen & Zäune detailliert (3D)',
        'lbl_jar': 'Minecraft .jar:',
        'sec_out': '4. Ausgabe & The Zone',
        'lbl_out': 'Ausgabe (.glb):',
        'btn_zone': 'The Zone…',
        'zone_hint': ('Wichtig für The Zone: Die Datei muss unter custom_maps\\<Name>\\<Name>.glb liegen '
                      '– Ordnername und Dateiname müssen exakt identisch sein, sonst bleibt die Map im Spiel leer.'),
        'btn_build': 'Map erstellen',
        'btn_cancel': 'Abbrechen',
        'log_cancelled': 'Export abgebrochen.',
        'preview_title': 'Top-Down Vorschau',
        'preview_wait': 'Welt wählen für Vorschau',
        'preview_loading': 'Lade Vorschau…',
        'preview_refining': 'Verfeinere…',
        'preview_ready': 'Bereit',
        'preview_empty': 'Bitte zuerst eine Minecraft-Welt wählen',
        'preview_no_regs': 'Keine Regionen in %s',
        'preview_err': 'Vorschau: %s',
        'btn_fit_sel': 'Auswahl',
        'btn_fit_pl': 'Spieler',
        'btn_fit_all': 'Ganze Welt',
        'preview_help': ('Links ziehen: Bereich wählen / Kanten ziehen  •  '
                         'Rechts ziehen: Verschieben  •  Mausrad: Zoom'),
        'blocks_unit': '%d Blöcke',
        'player_tag': 'Spieler',
        'sel_pill': 'X %d, Z %d  •  %d × %d Blöcke (%s)',
        'dlg_world_title': 'Minecraft-Weltordner wählen',
        'dlg_zone_dir': 'Ordner "custom_maps" (oder The Zone FPV) wählen',
        'dlg_zone_name_title': 'Map-Name für The Zone',
        'dlg_zone_name_msg': 'Name der Custom Map\n(Ordner und .glb-Datei erhalten exakt denselben Namen):',
        'dlg_err': 'Fehler',
        'err_nums': 'Bitte gültige Zahlen eingeben.',
        'err_rad': 'Der Radius muss mindestens 1 sein.',
        'err_missing': 'Bitte Welt und Ausgabedatei wählen.',
        'dlg_big_title': 'Großer Bereich',
        'dlg_big_msg': ('Ein Radius über 400 kann sehr lange dauern und riesige Dateien erzeugen. '
                        'Trotzdem fortfahren?'),
        'dlg_far_title': 'Mitte weit vom Spieler entfernt',
        'dlg_far_msg': ('Die Mitte (X %d / Z %d) liegt weit von der Spielerposition (X %d / Z %d) entfernt.\n\n'
                        'Mitte auf die Spielerposition setzen?'),
        'dlg_zfolder_title': 'The Zone Ordnerstruktur',
        'dlg_zfolder_msg': ('In "custom_maps" braucht jede Map einen eigenen Unterordner:\n\n'
                            '  %s\n\nAutomatisch dorthin speichern?'),
        'dlg_zfile_title': 'The Zone Dateiname',
        'dlg_zfile_msg': ('In The Zone muss die .glb-Datei genauso heißen wie ihr Ordner ("%s"), '
                          'sonst bleibt die Map leer.\n\nAls "%s" speichern?'),
        'dlg_player_title': 'Spielerposition',
        'msg_no_player': 'In dieser Welt wurde keine Spielerposition gefunden.',
        'dlg_wmid_title': 'Welt-Mitte',
        'msg_no_regs': 'Keine Region-Dateien in dieser Welt gefunden.',
        'log_init': '1) Welt wählen  2) Bereich in der Vorschau ziehen  3) "Map erstellen"',
        'log_player': 'Spielerposition: X %d  Y %d  Z %d',
        'log_no_player': 'Keine Spielerposition in level.dat gefunden.',
        'log_err': 'FEHLER: %s',
        'log_world': 'Welt: %s',
        'log_rdir': 'Region-Ordner: %s  (%d Dateien)',
        'err_no_mca': 'Im Region-Ordner %s gibt es keine .mca-Dateien.',
        'err_no_data_area': 'Im gewählten Bereich hat die Welt keine Daten.\n%s',
        'log_hm': 'Ermittle Höhenbereich über Heightmaps …',
        'log_no_hm': '  keine Heightmaps gefunden - nehme Y %d..%d',
        'log_bounds': 'Bereich: X %d..%d  Z %d..%d  Y %d..%d  (%d × %d × %d Blöcke, %s)',
        'log_chunks': '  Chunks gelesen: %d / %d',
        'log_chunks_data': 'Chunks mit Daten: %d / %d',
        'log_btypes': 'Blocktypen / Zustände gefunden: %d',
        'err_no_chunks': 'Im gewählten Bereich wurden keine generierten Chunks gefunden.\n%s',
        'err_no_blocks': 'Im gewählten Bereich wurden keine Blöcke gefunden (Y-Bereich %d..%d evtl. falsch?).',
        'log_faces': 'Suche sichtbare Flächen …',
        'log_layer': '  Ebene %d / %d',
        'log_greedy': 'Optimiere Flächen (Greedy-Meshing) …',
        'log_quads': 'Quads: %d  (Dreiecke: %d)',
        'log_tex_from': 'Texturen aus: %s',
        'log_tex_fail': 'Texturen konnten nicht geladen werden (%s) - verwende Farben',
        'log_tex_emb': 'Texturen eingebettet: %d',
        'log_done': 'Fertig: %s  (%.1f MB, %.0f × %.0f m)',
        'log_zone_hint': ('Hinweis The Zone: Datei nach custom_maps\\<Name>\\<Name>.glb kopieren '
                          '(Ordnername und Dateiname müssen gleich sein).'),
        'log_large_warn': 'Achtung: Sehr große Datei - das Laden im Spiel kann sehr lange dauern.',
        'err_world_not_found': 'Der gewählte Welt-Ordner existiert nicht:\n%s',
        'err_world_is_saves': ('Du hast den "saves"-Übersichtsordner gewählt statt einer einzelnen Welt.\n\n'
                               'Bitte wähle direkt einen der Welt-Unterordner (z. B.: %s).'),
        'err_world_invalid': ('Der gewählte Ordner ist keine gültige Minecraft-Welt '
                              '(kein "region"-Ordner gefunden):\n%s'),
        'err_world_no_dim': 'In der Dimension "%s" wurden keine .mca-Regiondateien gefunden.',
        'dlg_world_sub_title': 'Unterordner gewählt',
        'dlg_world_sub_msg': ('Du hast den "region"-Unterordner gewählt.\n'
                              'Soll stattdessen der eigentliche Welt-Ordner verwendet werden?\n\n  %s'),
        'err_out_drive': 'Das Ziellaufwerk / der Zielpfad ist ungültig:\n%s',
        'dlg_not_zone_title': 'Ausgabeordner für The Zone',
        'dlg_not_zone_switch_msg': ('Die gewählte Ausgabedatei liegt nicht im The-Zone-Ordner '
                                    '"custom_maps\\<Name>\\<Name>.glb":\n  %s\n\n'
                                    'Soll stattdessen direkt in den erkannten The-Zone-Ordner gespeichert werden?\n  %s\n\n'
                                    '(Ja = The Zone verwenden  |  Nein = trotzdem hier speichern  |  Abbrechen = zurück)'),
        'dlg_not_zone_confirm_msg': ('Hinweis: Dieser Pfad entspricht nicht der The-Zone-Struktur '
                                     '"custom_maps\\<Name>\\<Name>.glb":\n  %s\n\n'
                                     'Damit die Map im Spiel lädt, muss sie dort liegen.\nTrotzdem hierhin exportieren?'),
    },
    'en': {
        'title': 'mc2zone – Minecraft → The Zone',
        'subtitle': '   Minecraft Java World (1.2 – 1.21+)  →  The Zone FPV Custom Map (.glb)',
        'sec_world': '1. World & Source',
        'lbl_world': 'Minecraft World:',
        'lbl_dim': 'Dimension:',
        'no_world': 'No world selected',
        'regions_n': '%d regions',
        'sec_area': '2. Area & Scale',
        'lbl_shape': 'Shape:',
        'shape_rect': 'Rectangle',
        'shape_round': 'Round / Ellipse',
        'lock_11': '1:1 (Square/Circle)',
        'lbl_center': 'Center X / Z:',
        'btn_player': 'Player Pos.',
        'btn_wmid': 'World Center',
        'lbl_rad': 'Radius X / Z:',
        'size_info': 'Area: %.0f × %.0f m  (%d × %d blocks, %s, ~%d chunks)',
        'lbl_ym': 'Height Y / Scale:',
        'lbl_scale': 'm/block',
        'sec_look': '3. Appearance & Textures',
        'chk_water': 'Include water',
        'chk_tex': 'Use original .jar textures',
        'chk_detailed': 'Detailed stairs, slabs & fences (3D)',
        'lbl_jar': 'Minecraft .jar:',
        'sec_out': '4. Output & The Zone',
        'lbl_out': 'Output (.glb):',
        'btn_zone': 'The Zone…',
        'zone_hint': ('Important for The Zone: Save the file as custom_maps\\<Name>\\<Name>.glb '
                      '– folder name and file name must match exactly, otherwise the map loads empty.'),
        'btn_build': 'Create Map',
        'btn_cancel': 'Cancel',
        'log_cancelled': 'Export cancelled.',
        'preview_title': 'Top-Down Preview',
        'preview_wait': 'Select a world to preview',
        'preview_loading': 'Loading preview…',
        'preview_refining': 'Refining…',
        'preview_ready': 'Ready',
        'preview_empty': 'Please select a Minecraft world first',
        'preview_no_regs': 'No regions in %s',
        'preview_err': 'Preview: %s',
        'btn_fit_sel': 'Selection',
        'btn_fit_pl': 'Player',
        'btn_fit_all': 'Whole World',
        'preview_help': ('Left drag: select area / resize handles  •  '
                         'Right drag: pan  •  Wheel: zoom'),
        'blocks_unit': '%d blocks',
        'player_tag': 'Player',
        'sel_pill': 'X %d, Z %d  •  %d × %d blocks (%s)',
        'dlg_world_title': 'Select Minecraft World Folder',
        'dlg_zone_dir': 'Select "custom_maps" (or The Zone FPV) folder',
        'dlg_zone_name_title': 'Map Name for The Zone',
        'dlg_zone_name_msg': 'Custom map name\n(folder and .glb file will share this exact name):',
        'dlg_err': 'Error',
        'err_nums': 'Please enter valid numbers.',
        'err_rad': 'Radius must be at least 1.',
        'err_missing': 'Please choose a world and an output file.',
        'dlg_big_title': 'Large Area',
        'dlg_big_msg': ('A radius over 400 may take a long time and produce huge files. '
                        'Continue anyway?'),
        'dlg_far_title': 'Center Far From Player',
        'dlg_far_msg': ('The center (X %d / Z %d) is far from the player position (X %d / Z %d).\n\n'
                        'Move center to player position?'),
        'dlg_zfolder_title': 'The Zone Folder Structure',
        'dlg_zfolder_msg': ('Inside "custom_maps", each map needs its own subfolder:\n\n'
                            '  %s\n\nSave there automatically?'),
        'dlg_zfile_title': 'The Zone File Name',
        'dlg_zfile_msg': ('In The Zone, the .glb file must have the exact same name as its folder ("%s"), '
                          'otherwise the map will load empty.\n\nSave as "%s"?'),
        'dlg_player_title': 'Player Position',
        'msg_no_player': 'No player position was found in this world.',
        'dlg_wmid_title': 'World Center',
        'msg_no_regs': 'No region files found in this world.',
        'log_init': '1) Select world  2) Drag area in preview  3) "Create Map"',
        'log_player': 'Player position: X %d  Y %d  Z %d',
        'log_no_player': 'No player position found in level.dat.',
        'log_err': 'ERROR: %s',
        'log_world': 'World: %s',
        'log_rdir': 'Region folder: %s  (%d files)',
        'err_no_mca': 'No .mca files found in region folder %s.',
        'err_no_data_area': 'The world has no data in the selected area.\n%s',
        'log_hm': 'Detecting height range via heightmaps …',
        'log_no_hm': '  no heightmaps found - using Y %d..%d',
        'log_bounds': 'Area: X %d..%d  Z %d..%d  Y %d..%d  (%d × %d × %d blocks, %s)',
        'log_chunks': '  Chunks read: %d / %d',
        'log_chunks_data': 'Chunks with data: %d / %d',
        'log_btypes': 'Block types / states found: %d',
        'err_no_chunks': 'No generated chunks found in the selected area.\n%s',
        'err_no_blocks': 'No blocks found in the selected area (Y range %d..%d might be wrong?).',
        'log_faces': 'Finding visible faces …',
        'log_layer': '  Layer %d / %d',
        'log_greedy': 'Optimizing faces (Greedy Meshing) …',
        'log_quads': 'Quads: %d  (Triangles: %d)',
        'log_tex_from': 'Textures from: %s',
        'log_tex_fail': 'Could not load textures (%s) - using solid colors',
        'log_tex_emb': 'Textures embedded: %d',
        'log_done': 'Done: %s  (%.1f MB, %.0f × %.0f m)',
        'log_zone_hint': ('The Zone tip: copy file to custom_maps\\<Name>\\<Name>.glb '
                          '(folder name and file name must match).'),
        'log_large_warn': 'Warning: Very large file - loading in-game may take a long time.',
        'err_world_not_found': 'The selected world folder does not exist:\n%s',
        'err_world_is_saves': ('You selected the "saves" container folder instead of an individual world.\n\n'
                               'Please choose one of the world subfolders directly (e.g.: %s).'),
        'err_world_invalid': ('The selected folder is not a valid Minecraft world '
                              '(no "region" folder found):\n%s'),
        'err_world_no_dim': 'No .mca region files were found in dimension "%s".',
        'dlg_world_sub_title': 'Subfolder Selected',
        'dlg_world_sub_msg': ('You selected the "region" subfolder.\n'
                              'Use the parent Minecraft world folder instead?\n\n  %s'),
        'err_out_drive': 'The target drive / path is invalid:\n%s',
        'dlg_not_zone_title': 'Output Folder for The Zone',
        'dlg_not_zone_switch_msg': ('The selected output file is not inside The Zone\'s '
                                    '"custom_maps\\<Name>\\<Name>.glb" folder:\n  %s\n\n'
                                    'Save directly into the detected The Zone folder instead?\n  %s\n\n'
                                    '(Yes = use The Zone  |  No = export here anyway  |  Cancel = go back)'),
        'dlg_not_zone_confirm_msg': ('Note: This path does not match The Zone\'s required structure '
                                     '"custom_maps\\<Name>\\<Name>.glb":\n  %s\n\n'
                                     'Export to this folder anyway?'),
    },
}


def tr(lang, key, *args):
    tbl = TR.get(lang, TR['de'])
    s = tbl.get(key, TR['de'].get(key, key))
    return (s % args) if args else s

# =============================================================================
# NBT
# =============================================================================


_NBT_FIXED = (0, 1, 2, 4, 8, 4, 8)
_ZERO_4096 = bytes(4096)


class NBTReader:
    def __init__(self, data):
        self.d = data
        self.p = 0

    def _u(self, fmt, n):
        v = struct.unpack_from(fmt, self.d, self.p)[0]
        self.p += n
        return v

    def _str(self):
        n = self._u('>H', 2)
        s = self.d[self.p:self.p + n].decode('utf-8', 'replace')
        self.p += n
        return s

    def _skip_str(self):
        n = self._u('>H', 2)
        self.p += n

    def skip(self, t):
        if 1 <= t <= 6:
            self.p += _NBT_FIXED[t]
        elif t == 7:
            n = self._u('>i', 4)
            self.p += n
        elif t == 8:
            n = self._u('>H', 2)
            self.p += n
        elif t == 9:
            et = self._u('>b', 1)
            n = self._u('>i', 4)
            if 1 <= et <= 6:
                self.p += n * _NBT_FIXED[et]
            else:
                for _ in range(n):
                    self.skip(et)
        elif t == 10:
            while True:
                tt = self._u('>b', 1)
                if tt == 0:
                    return
                self._skip_str()
                self.skip(tt)
        elif t == 11:
            n = self._u('>i', 4)
            self.p += 4 * n
        elif t == 12:
            n = self._u('>i', 4)
            self.p += 8 * n
        else:
            raise ValueError('Unbekannter NBT-Tag %d' % t)

    def payload(self, t):
        if t == 1: return self._u('>b', 1)
        if t == 2: return self._u('>h', 2)
        if t == 3: return self._u('>i', 4)
        if t == 4: return self._u('>q', 8)
        if t == 5: return self._u('>f', 4)
        if t == 6: return self._u('>d', 8)
        if t == 7:
            n = self._u('>i', 4)
            v = self.d[self.p:self.p + n]
            self.p += n
            return v
        if t == 8: return self._str()
        if t == 9:
            et = self._u('>b', 1)
            n = self._u('>i', 4)
            return [self.payload(et) for _ in range(n)]
        if t == 10:
            c = {}
            while True:
                tt = self._u('>b', 1)
                if tt == 0:
                    return c
                name = self._str()
                c[name] = self.payload(tt)
        if t == 11:
            n = self._u('>i', 4)
            v = struct.unpack_from('>%di' % n, self.d, self.p)
            self.p += 4 * n
            return v
        if t == 12:  # long array -> als unsigned fuer Bit-Operationen
            n = self._u('>i', 4)
            v = struct.unpack_from('>%dQ' % n, self.d, self.p)
            self.p += 8 * n
            return v
        raise ValueError('Unbekannter NBT-Tag %d' % t)

    def _read_section(self):
        c = {}
        while True:
            tt = self._u('>b', 1)
            if tt == 0:
                return c
            name = self._str()
            if name in ('Y', 'block_states', 'Palette', 'BlockStates', 'Blocks', 'Data', 'Add'):
                c[name] = self.payload(tt)
            else:
                self.skip(tt)

    def _read_sections_list(self):
        et = self._u('>b', 1)
        n = self._u('>i', 4)
        if et == 10:
            return [self._read_section() for _ in range(n)]
        return [self.payload(et) for _ in range(n)]

    def _read_level_minimal(self):
        c = {}
        while True:
            tt = self._u('>b', 1)
            if tt == 0:
                return c
            name = self._str()
            if name == 'Sections' and tt == 9:
                c[name] = self._read_sections_list()
            elif name in ('Heightmaps', 'HeightMap'):
                c[name] = self.payload(tt)
            else:
                self.skip(tt)

    def _read_level_heightmaps(self):
        c = {}
        while True:
            tt = self._u('>b', 1)
            if tt == 0:
                return c
            name = self._str()
            if name in ('Heightmaps', 'HeightMap'):
                c[name] = self.payload(tt)
            else:
                self.skip(tt)

    def root(self):
        t = self._u('>b', 1)
        self._str()
        return self.payload(t)

    def root_heightmaps_only(self):
        t = self._u('>b', 1)
        self._skip_str()
        if t != 10:
            return self.payload(t)
        c = {}
        while True:
            tt = self._u('>b', 1)
            if tt == 0:
                return c
            name = self._str()
            if name == 'Level' and tt == 10:
                c[name] = self._read_level_heightmaps()
            elif name in ('DataVersion', 'Heightmaps'):
                c[name] = self.payload(tt)
            else:
                self.skip(tt)

    def root_chunk_minimal(self):
        t = self._u('>b', 1)
        self._skip_str()
        if t != 10:
            return self.payload(t)
        c = {}
        while True:
            tt = self._u('>b', 1)
            if tt == 0:
                return c
            name = self._str()
            if name == 'sections' and tt == 9:
                c[name] = self._read_sections_list()
            elif name == 'Level' and tt == 10:
                c[name] = self._read_level_minimal()
            elif name in ('DataVersion', 'Heightmaps'):
                c[name] = self.payload(tt)
            else:
                self.skip(tt)


def read_nbt_file(path):
    raw = open(path, 'rb').read()
    try:
        raw = gzip.decompress(raw)
    except OSError:
        pass
    return NBTReader(raw).root()


# =============================================================================
# Welt / Regionen / Chunks
# =============================================================================

DIMENSIONS = {
    'overworld': 'region',
    'nether': os.path.join('DIM-1', 'region'),
    'end': os.path.join('DIM1', 'region'),
}


class World:
    def __init__(self, path, dim='overworld', meta_cache=None):
        self.path = path
        self.dim = dim
        if os.path.basename(os.path.normpath(path)).lower() == 'level.dat':
            path = os.path.dirname(path)
            self.path = path
        cands = [os.path.join(path, DIMENSIONS[dim]),
                 os.path.join(path, 'dimensions', 'minecraft', {'overworld': 'overworld', 'nether': 'the_nether',
                                                               'end': 'the_end'}[dim], 'region')]
        def count(d):
            try:
                return sum(1 for f in os.listdir(d) if f.endswith('.mca'))
            except OSError:
                return -1
        rkey = (os.path.normcase(os.path.abspath(path)), dim)
        cached = meta_cache.get(rkey) if meta_cache is not None else None
        if cached is not None:
            self.rdir = cached['rdir']
        else:
            self.rdir = max(cands, key=count)
            if count(self.rdir) < 0:
                raise FileNotFoundError('Region-Ordner nicht gefunden: %s' % cands[0])
            if meta_cache is not None:
                cached = meta_cache[rkey] = {'rdir': self.rdir, 'regions': None, 'region_set': None, 'hdrs': {}}
        self._mcache = cached
        self._cache = {}
        self._regions = cached['regions'] if cached is not None else None
        self._region_set = cached['region_set'] if cached is not None else None
        self._hdrs = cached['hdrs'] if cached is not None else {}
        self._files = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        """Schliesst geoeffnete Region-Dateien."""
        for f in self._files.values():
            try:
                f.close()
            except OSError:
                pass
        self._files.clear()

    def regions(self):
        """Liste der vorhandenen Regionen (rx, rz)."""
        if self._regions is not None:
            return self._regions
        out = []
        try:
            with os.scandir(self.rdir) as it:
                for entry in it:
                    p = entry.name.split('.')
                    if len(p) == 4 and p[0] == 'r' and p[3] == 'mca':
                        try:
                            if entry.stat().st_size >= 8192:
                                out.append((int(p[1]), int(p[2])))
                        except (ValueError, OSError):
                            pass
        except OSError:
            pass
        self._regions = out
        if self._mcache is not None:
            self._mcache['regions'] = out
        return out

    def region_set(self):
        if self._region_set is None:
            self._region_set = frozenset(self.regions())
            if self._mcache is not None:
                self._mcache['region_set'] = self._region_set
        return self._region_set

    def extent_hint(self):
        regs = self.regions()
        if not regs:
            return 'Die Welt enthaelt keine Region-Dateien.'
        xs = [r[0] for r in regs]; zs = [r[1] for r in regs]
        mx = sum(xs) / len(xs); mz = sum(zs) / len(zs)
        best = min(regs, key=lambda r: (r[0] - mx) ** 2 + (r[1] - mz) ** 2)
        return ('Die Welt hat Daten etwa bei X %d..%d, Z %d..%d (%d Regionen).\n'
                'Tipp: Mitte z.B. auf X %d / Z %d setzen oder "Spielerposition uebernehmen" klicken.'
                % (min(xs) * 512, max(xs) * 512 + 511, min(zs) * 512, max(zs) * 512 + 511, len(regs),
                   best[0] * 512 + 256, best[1] * 512 + 256))

    def _file(self, rx, rz):
        key = (rx, rz)
        f = self._files.get(key)
        if f is None:
            if len(self._files) >= 8:
                old_key = next(iter(self._files))
                try:
                    self._files.pop(old_key).close()
                except OSError:
                    pass
            fn = os.path.join(self.rdir, 'r.%d.%d.mca' % (rx, rz))
            f = open(fn, 'rb')
            self._files[key] = f
        return f

    def _hdr(self, rx, rz):
        key = (rx, rz)
        if key not in self._hdrs:
            if key not in self.region_set():
                self._hdrs[key] = None
            else:
                try:
                    f = self._file(rx, rz)
                    f.seek(0)
                    hdr = f.read(4096)
                    self._hdrs[key] = hdr if len(hdr) == 4096 else None
                except OSError:
                    self._hdrs[key] = None
        return self._hdrs[key]

    def chunk_loc(self, cx, cz):
        """Liefert (sector_offset, sector_count) oder (0, 0), falls kein Chunk vorhanden."""
        hdr = self._hdr(cx >> 5, cz >> 5)
        if not hdr:
            return 0, 0
        i = 4 * ((cx & 31) + (cz & 31) * 32)
        off = (hdr[i] << 16) | (hdr[i + 1] << 8) | hdr[i + 2]
        cnt = hdr[i + 3]
        return (off, cnt if cnt > 0 else 1) if off >= 2 else (0, 0)

    def has_chunk(self, cx, cz):
        return self.chunk_loc(cx, cz)[0] != 0

    def _region(self, rx, rz):
        key = (rx, rz)
        if key not in self._cache:
            fn = os.path.join(self.rdir, 'r.%d.%d.mca' % (rx, rz))
            self._cache[key] = open(fn, 'rb').read() if os.path.exists(fn) else None
        return self._cache[key]

    def read_region_bytes(self, rx, rz):
        """Liest eine Region-Datei einmalig als Bytes ohne sie im Cache zu halten."""
        if (rx, rz) not in self.region_set():
            return None
        fn = os.path.join(self.rdir, 'r.%d.%d.mca' % (rx, rz))
        try:
            with open(fn, 'rb') as f:
                return f.read()
        except OSError:
            return None

    def chunk_from_bytes(self, data, cx, cz, minimal=True, heightmaps_only=False):
        if not data or len(data) < 8192:
            return None
        i = 4 * ((cx & 31) + (cz & 31) * 32)
        off = (data[i] << 16) | (data[i + 1] << 8) | data[i + 2]
        if off < 2:
            return None
        p = off * 4096
        if p + 5 > len(data):
            return None
        length = struct.unpack_from('>I', data, p)[0]
        if length < 1:
            return None
        comp = data[p + 4]
        raw = data[p + 5:p + 4 + length]
        if comp & 128:  # Chunk in externer .mcc-Datei
            fn = os.path.join(self.rdir, 'c.%d.%d.mcc' % (cx, cz))
            with open(fn, 'rb') as mf:
                raw = mf.read()
            comp &= 127
        if comp == 1:
            raw = gzip.decompress(raw)
        elif comp == 2:
            raw = zlib.decompress(raw)
        elif comp == 3:
            pass
        else:
            raise ValueError('Chunk-Kompression %d wird nicht unterstuetzt (LZ4?)' % comp)
        rdr = NBTReader(raw)
        if heightmaps_only:
            return rdr.root_heightmaps_only()
        return rdr.root_chunk_minimal() if minimal else rdr.root()

    def chunk(self, cx, cz, minimal=True, heightmaps_only=False):
        rx, rz = cx >> 5, cz >> 5
        if (rx, rz) in self._cache:
            return self.chunk_from_bytes(self._cache[(rx, rz)], cx, cz, minimal, heightmaps_only)
        off, cnt = self.chunk_loc(cx, cz)
        if off == 0:
            return None
        f = self._file(rx, rz)
        f.seek(off * 4096)
        buf = f.read(cnt * 4096)
        if len(buf) < 5:
            return None
        length, comp = struct.unpack_from('>IB', buf, 0)
        if length < 1:
            return None
        if 4 + length > len(buf):
            buf += f.read((4 + length) - len(buf))
        raw = buf[5:4 + length]
        if comp & 128:  # Chunk in externer .mcc-Datei
            fn = os.path.join(self.rdir, 'c.%d.%d.mcc' % (cx, cz))
            with open(fn, 'rb') as mf:
                raw = mf.read()
            comp &= 127
        if comp == 1:
            raw = gzip.decompress(raw)
        elif comp == 2:
            raw = zlib.decompress(raw)
        elif comp == 3:
            pass
        else:
            raise ValueError('Chunk-Kompression %d wird nicht unterstuetzt (LZ4?)' % comp)
        rdr = NBTReader(raw)
        if heightmaps_only:
            return rdr.root_heightmaps_only()
        return rdr.root_chunk_minimal() if minimal else rdr.root()


def unpack_longs(longs, count, spanning):
    """Entpackt gepackte Palette-Indizes aus einem Long-Array."""
    n = len(longs)
    if n == 0:
        return [0] * count
    if spanning:
        bits = n * 64 // count
        big = 0
        for i, L in enumerate(longs):
            big |= L << (64 * i)
        mask = (1 << bits) - 1
        return [(big >> (k * bits)) & mask for k in range(count)]
    per = -(-count // n)          # ceil
    bits = 64 // per
    mask = (1 << bits) - 1
    shifts = [k * bits for k in range(per)]
    out = []
    ext = out.extend
    for L in longs:
        ext([(L >> s) & mask for s in shifts])
    del out[count:]
    return out


def unpack_one(longs, k, spanning, count=4096):
    """Entpackt genau einen Palette-Index k aus einem Long-Array."""
    n = len(longs)
    if n == 0:
        return 0
    if spanning:
        bits = n * 64 // count
        if bits <= 0:
            return 0
        bo = k * bits
        li = bo >> 6
        if li >= n:
            return 0
        sh = bo & 63
        v = longs[li] >> sh
        if sh + bits > 64 and li + 1 < n:
            v |= longs[li + 1] << (64 - sh)
        return v & ((1 << bits) - 1)
    per = -(-count // n)
    bits = 64 // per
    li, pos = divmod(k, per)
    if li >= n:
        return 0
    return (longs[li] >> (pos * bits)) & ((1 << bits) - 1)


def _make_modern_entry(entry):
    full = entry.get('Name', 'minecraft:air')
    n = short(full)
    props = entry.get('Properties')
    if not props:
        if n.endswith('_fence'):
            return (full, ('fence',))
        if n.endswith('_wall'):
            return (full, ('wall',))
        if n.endswith('_slab'):
            return (full, ('slab', 'bottom'))
        if n.endswith('_stairs'):
            return (full, ('stairs', 'north', 'bottom', 'straight'))
        if n.endswith('_fence_gate'):
            return (full, ('gate', 'north'))
        return full
    if n.endswith('_slab'):
        t = props.get('type', 'bottom')
        return full if t == 'double' else (full, ('slab', 'top' if t == 'top' else 'bottom'))
    if n.endswith('_stairs'):
        return (full, ('stairs', props.get('facing', 'north'),
                       'top' if props.get('half') == 'top' else 'bottom',
                       props.get('shape', 'straight')))
    if n.endswith('_fence'):
        return (full, ('fence',))
    if n.endswith('_wall'):
        return (full, ('wall',))
    if n.endswith('_fence_gate'):
        if props.get('open') == 'true':
            return 'minecraft:air'
        return (full, ('gate', props.get('facing', 'north')))
    return full


def _make_legacy_entry(bid, meta, extra=None):
    full = legacy_name(bid, meta, extra)
    n = short(full)
    if n.endswith('_slab'):
        return (full, ('slab', 'top' if (meta & 8) else 'bottom'))
    if n.endswith('_stairs'):
        facing = ('east', 'west', 'south', 'north')[meta & 3]
        half = 'top' if (meta & 4) else 'bottom'
        return (full, ('stairs', facing, half, None))
    if n.endswith('_fence'):
        return (full, ('fence',))
    if n.endswith('_wall'):
        return (full, ('wall',))
    if n.endswith('_fence_gate'):
        if meta & 4:
            return 'minecraft:air'
        return (full, ('gate', ('south', 'west', 'north', 'east')[meta & 3]))
    return full


def chunk_sections(nbt, extra=None, detailed=False, sy_lo=None, sy_hi=None):
    """liefert (section_y, [blocknamen|eintrag], indices|None)"""
    dv = nbt.get('DataVersion', 0)
    spanning = dv < 2529  # vor 1.16: Werte duerfen ueber Long-Grenzen gehen
    if 'sections' in nbt:  # 1.18+
        for s in nbt['sections']:
            sy = s.get('Y', 0)
            if (sy_lo is not None and sy < sy_lo) or (sy_hi is not None and sy > sy_hi):
                continue
            bs = s.get('block_states')
            if not bs or 'palette' not in bs:
                continue
            pal = ([_make_modern_entry(e) for e in bs['palette']] if detailed
                   else [e.get('Name', 'minecraft:air') for e in bs['palette']])
            data = bs.get('data')
            yield sy, pal, (unpack_longs(data, 4096, spanning) if data else None)
    elif 'Level' in nbt:  # 1.13 - 1.17
        lvl = nbt['Level']
        for s in lvl.get('Sections', []):
            sy = s.get('Y', 0)
            if (sy_lo is not None and sy < sy_lo) or (sy_hi is not None and sy > sy_hi):
                continue
            if 'Palette' not in s:
                if 'Blocks' in s:  # bis 1.12: numerische Block-IDs
                    yield legacy_section(s, extra, detailed)
                continue
            pal = ([_make_modern_entry(e) for e in s['Palette']] if detailed
                   else [e.get('Name', 'minecraft:air') for e in s['Palette']])
            data = s.get('BlockStates')
            yield sy, pal, (unpack_longs(data, 4096, spanning) if data else None)


def chunk_heightmaps(nbt):
    hm = nbt.get('Heightmaps')
    if hm is None and 'Level' in nbt:
        hm = nbt['Level'].get('Heightmaps')
    return hm or {}


# ---- Altes Format (bis 1.12): numerische IDs -> moderne Namen ---------------

COLORS16 = ['white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime', 'pink', 'gray',
            'light_gray', 'cyan', 'purple', 'blue', 'brown', 'green', 'red', 'black']
_W6 = ['oak', 'spruce', 'birch', 'jungle', 'acacia', 'dark_oak']

# id -> name | (maske, [namen nach meta & maske])
LEGACY = {
    0: 'air', 1: (7, ['stone', 'granite', 'polished_granite', 'diorite', 'polished_diorite', 'andesite',
                      'polished_andesite', 'stone']),
    2: 'grass_block', 3: (3, ['dirt', 'coarse_dirt', 'podzol', 'dirt']), 4: 'cobblestone',
    5: (7, [w + '_planks' for w in _W6] + ['oak_planks'] * 2), 6: 'oak_sapling', 7: 'bedrock',
    8: 'water', 9: 'water', 10: 'lava', 11: 'lava', 12: (1, ['sand', 'red_sand']), 13: 'gravel',
    14: 'gold_ore', 15: 'iron_ore', 16: 'coal_ore',
    17: (3, ['oak_log', 'spruce_log', 'birch_log', 'jungle_log']),
    18: (3, ['oak_leaves', 'spruce_leaves', 'birch_leaves', 'jungle_leaves']),
    19: 'sponge', 20: 'glass', 21: 'lapis_ore', 22: 'lapis_block', 23: 'dispenser',
    24: (3, ['sandstone', 'chiseled_sandstone', 'cut_sandstone', 'sandstone']), 25: 'note_block',
    26: 'red_bed', 27: 'powered_rail', 28: 'detector_rail', 29: 'sticky_piston', 30: 'cobweb', 31: 'grass',
    32: 'dead_bush', 33: 'piston', 34: 'piston_head', 35: (15, [c + '_wool' for c in COLORS16]),
    36: 'moving_piston', 37: 'dandelion', 38: 'poppy', 39: 'brown_mushroom', 40: 'red_mushroom',
    41: 'gold_block', 42: 'iron_block',
    43: (7, ['smooth_stone', 'sandstone', 'oak_planks', 'cobblestone', 'bricks', 'stone_bricks',
             'nether_bricks', 'quartz_block']),
    44: (7, ['smooth_stone_slab', 'sandstone_slab', 'oak_slab', 'cobblestone_slab', 'brick_slab',
             'stone_brick_slab', 'nether_brick_slab', 'quartz_slab']),
    45: 'bricks', 46: 'tnt', 47: 'bookshelf', 48: 'mossy_cobblestone', 49: 'obsidian', 50: 'torch',
    51: 'fire', 52: 'spawner', 53: 'oak_stairs', 54: 'chest', 55: 'redstone_wire', 56: 'diamond_ore',
    57: 'diamond_block', 58: 'crafting_table', 59: 'wheat', 60: 'farmland', 61: 'furnace', 62: 'furnace',
    63: 'oak_sign', 64: 'oak_door', 65: 'ladder', 66: 'rail', 67: 'cobblestone_stairs', 68: 'oak_wall_sign',
    69: 'lever', 70: 'stone_pressure_plate', 71: 'iron_door', 72: 'oak_pressure_plate', 73: 'redstone_ore',
    74: 'redstone_ore', 75: 'redstone_wall_torch', 76: 'redstone_torch', 77: 'stone_button', 78: 'snow',
    79: 'ice', 80: 'snow_block', 81: 'cactus', 82: 'clay', 83: 'sugar_cane', 84: 'jukebox', 85: 'oak_fence',
    86: 'pumpkin', 87: 'netherrack', 88: 'soul_sand', 89: 'glowstone', 90: 'nether_portal',
    91: 'jack_o_lantern', 92: 'cake', 93: 'repeater', 94: 'repeater',
    95: (15, [c + '_stained_glass' for c in COLORS16]), 96: 'oak_trapdoor',
    97: (7, ['stone', 'cobblestone', 'stone_bricks', 'mossy_stone_bricks', 'cracked_stone_bricks',
             'chiseled_stone_bricks', 'stone', 'stone']),
    98: (3, ['stone_bricks', 'mossy_stone_bricks', 'cracked_stone_bricks', 'chiseled_stone_bricks']),
    99: 'brown_mushroom_block', 100: 'red_mushroom_block', 101: 'iron_bars', 102: 'glass_pane',
    103: 'melon', 104: 'pumpkin_stem', 105: 'melon_stem', 106: 'vine', 107: 'oak_fence_gate',
    108: 'brick_stairs', 109: 'stone_brick_stairs', 110: 'mycelium', 111: 'lily_pad', 112: 'nether_bricks',
    113: 'nether_brick_fence', 114: 'nether_brick_stairs', 115: 'nether_wart', 116: 'enchanting_table',
    117: 'brewing_stand', 118: 'cauldron', 119: 'end_portal', 120: 'end_portal_frame', 121: 'end_stone',
    122: 'dragon_egg', 123: 'redstone_lamp', 124: 'redstone_lamp',
    125: (7, [w + '_planks' for w in _W6] + ['oak_planks'] * 2),
    126: (7, [w + '_slab' for w in _W6] + ['oak_slab'] * 2), 127: 'cocoa', 128: 'sandstone_stairs',
    129: 'emerald_ore', 130: 'ender_chest', 131: 'tripwire_hook', 132: 'tripwire', 133: 'emerald_block',
    134: 'spruce_stairs', 135: 'birch_stairs', 136: 'jungle_stairs', 137: 'command_block', 138: 'beacon',
    139: (1, ['cobblestone_wall', 'mossy_cobblestone_wall']), 140: 'flower_pot', 141: 'carrots',
    142: 'potatoes', 143: 'oak_button', 144: 'skeleton_skull', 145: 'anvil', 146: 'trapped_chest',
    147: 'light_weighted_pressure_plate', 148: 'heavy_weighted_pressure_plate', 149: 'comparator',
    150: 'comparator', 151: 'daylight_detector', 152: 'redstone_block', 153: 'nether_quartz_ore',
    154: 'hopper', 155: (3, ['quartz_block', 'chiseled_quartz_block', 'quartz_pillar', 'quartz_pillar']),
    156: 'quartz_stairs', 157: 'activator_rail', 158: 'dropper',
    159: (15, [c + '_terracotta' for c in COLORS16]),
    160: (15, [c + '_stained_glass_pane' for c in COLORS16]),
    161: (1, ['acacia_leaves', 'dark_oak_leaves']), 162: (1, ['acacia_log', 'dark_oak_log']),
    163: 'acacia_stairs', 164: 'dark_oak_stairs', 165: 'slime_block', 166: 'barrier', 167: 'iron_trapdoor',
    168: (3, ['prismarine', 'prismarine_bricks', 'dark_prismarine', 'prismarine']), 169: 'sea_lantern',
    170: 'hay_block', 171: (15, [c + '_carpet' for c in COLORS16]), 172: 'terracotta', 173: 'coal_block',
    174: 'packed_ice', 175: (7, ['sunflower', 'lilac', 'tall_grass', 'large_fern', 'rose_bush', 'peony',
                                 'tall_grass', 'tall_grass']),
    176: 'white_banner', 177: 'white_wall_banner', 178: 'daylight_detector',
    179: (3, ['red_sandstone', 'chiseled_red_sandstone', 'cut_red_sandstone', 'red_sandstone']),
    180: 'red_sandstone_stairs', 181: 'red_sandstone', 182: 'red_sandstone_slab',
    183: 'spruce_fence_gate', 184: 'birch_fence_gate', 185: 'jungle_fence_gate', 186: 'dark_oak_fence_gate',
    187: 'acacia_fence_gate', 188: 'spruce_fence', 189: 'birch_fence', 190: 'jungle_fence',
    191: 'dark_oak_fence', 192: 'acacia_fence', 193: 'spruce_door', 194: 'birch_door', 195: 'jungle_door',
    196: 'acacia_door', 197: 'dark_oak_door', 198: 'end_rod', 199: 'chorus_plant', 200: 'chorus_flower',
    201: 'purpur_block', 202: 'purpur_pillar', 203: 'purpur_stairs', 204: 'purpur_block', 205: 'purpur_slab',
    206: 'end_stone_bricks', 207: 'beetroots', 208: 'dirt_path', 209: 'end_gateway',
    210: 'repeating_command_block', 211: 'chain_command_block', 212: 'frosted_ice', 213: 'magma_block',
    214: 'nether_wart_block', 215: 'red_nether_bricks', 216: 'bone_block', 217: 'structure_void',
    218: 'observer', 255: 'structure_block',
}
for _i, _c in enumerate(COLORS16):
    LEGACY[219 + _i] = _c + '_shulker_box'
    LEGACY[235 + _i] = _c + '_glazed_terracotta'
LEGACY[251] = (15, [c + '_concrete' for c in COLORS16])
LEGACY[252] = (15, [c + '_concrete_powder' for c in COLORS16])


def legacy_name(bid, meta, extra=None):
    e = LEGACY.get(bid)
    if e is None:
        if extra and bid in extra:
            return extra[bid]
        return 'modded_block_%d' % bid
    if isinstance(e, tuple):
        return 'minecraft:' + e[1][meta & e[0]]
    return 'minecraft:' + e


def legacy_section(s, extra=None, detailed=False):
    """Wandelt eine Section im alten Format (Blocks/Data/Add) in (Y, palette, indices) um."""
    blocks = s['Blocks']
    add = s.get('Add')
    if add is None and blocks == _ZERO_4096:
        return s['Y'], ['minecraft:air'], None
    data = s.get('Data') or bytes(2048)
    keys = [0] * 4096
    for i in range(4096):
        b = blocks[i] & 0xFF
        d = data[i >> 1]
        meta = (d >> 4) if (i & 1) else (d & 15)
        if add is not None:
            a = add[i >> 1]
            b |= ((a >> 4) if (i & 1) else (a & 15)) << 8
        keys[i] = (b << 4) | meta
    pal_of = {}
    pal = []
    idx = [0] * 4096
    for i, k in enumerate(keys):
        p = pal_of.get(k)
        if p is None:
            p = pal_of[k] = len(pal)
            pal.append(_make_legacy_entry(k >> 4, k & 15, extra) if detailed
                       else legacy_name(k >> 4, k & 15, extra))
        idx[i] = p
    return s['Y'], pal, (idx if len(pal) > 1 else None)


def legacy_registry(world_path):
    """Forge-Block-IDs (Mods) aus level.dat lesen: {id: 'mod:name'}"""
    try:
        root = read_nbt_file(os.path.join(world_path, 'level.dat'))
        ids = root['FML']['Registries']['minecraft:blocks']['ids']
        return {e['V']: e['K'] for e in ids if not e['K'].startswith('minecraft:')}
    except Exception:
        return {}


# =============================================================================
# Block-Klassifizierung & Farben
# =============================================================================

def short(name):
    return name.split(':', 1)[1] if ':' in name else name


SKIP_EXACT = set("""
air cave_air void_air light barrier structure_void short_grass grass tall_grass fern large_fern dead_bush
seagrass tall_seagrass kelp kelp_plant vine cave_vines cave_vines_plant glow_lichen sugar_cane wheat carrots
potatoes beetroots melon_stem pumpkin_stem attached_melon_stem attached_pumpkin_stem cobweb fire soul_fire snow
redstone_wire tripwire tripwire_hook lever ladder torch wall_torch soul_torch soul_wall_torch redstone_torch
redstone_wall_torch lantern soul_lantern flower_pot lily_pad bubble_column sweet_berry_bush bamboo_sapling
hanging_roots spore_blossom small_dripleaf big_dripleaf_stem pointed_dripstone twisting_vines twisting_vines_plant
weeping_vines weeping_vines_plant nether_sprouts crimson_roots warped_roots crimson_fungus warped_fungus
brown_mushroom red_mushroom sculk_vein frogspawn pink_petals torchflower torchflower_crop pitcher_crop pitcher_plant
end_rod chain iron_bars scaffolding nether_portal end_portal end_gateway rail powered_rail detector_rail
activator_rail repeater comparator dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip
pink_tulip oxeye_daisy cornflower lily_of_the_valley wither_rose sunflower lilac rose_bush peony cocoa nether_wart
short_dry_grass tall_dry_grass bush firefly_bush leaf_litter wildflowers resin_clump pale_hanging_moss
open_eyeblossom closed_eyeblossom bamboo moving_piston piston_head
""".split())
SKIP_SUFFIX = ('_sapling', '_button', '_pressure_plate', '_sign', '_banner', '_carpet', 'candle', '_head',
               '_skull', '_coral', '_coral_fan', '_coral_wall_fan', '_torch', '_door', '_trapdoor', '_pane',
               'amethyst_bud', 'amethyst_cluster', '_rail', '_bed', '_wall_hanging_sign', '_hanging_sign',
               '_propagule', 'mangrove_propagule')
SKIP_PREFIX = ('potted_',)


def is_skipped(n):
    return n in SKIP_EXACT or n.endswith(SKIP_SUFFIX) or n.startswith(SKIP_PREFIX)


def is_transparent(n):
    return (('glass' in n) or n.endswith('_leaves') or n in ('water', 'ice', 'frosted_ice', 'slime_block',
                                                               'honey_block', 'spawner', 'beacon'))


DYES = {
    'light_gray': (0.56, 0.56, 0.53), 'light_blue': (0.23, 0.69, 0.85),
    'white': (0.92, 0.92, 0.92), 'orange': (0.94, 0.46, 0.08), 'magenta': (0.75, 0.27, 0.71),
    'yellow': (0.97, 0.78, 0.15), 'lime': (0.44, 0.73, 0.10), 'pink': (0.93, 0.55, 0.67),
    'gray': (0.25, 0.27, 0.29), 'cyan': (0.08, 0.54, 0.57), 'purple': (0.47, 0.16, 0.68),
    'blue': (0.21, 0.22, 0.62), 'brown': (0.45, 0.28, 0.16), 'green': (0.33, 0.43, 0.11),
    'red': (0.63, 0.15, 0.13), 'black': (0.08, 0.08, 0.10),
}
DYE_ORDER = sorted(DYES, key=len, reverse=True)

WOODS = {
    'pale_oak': (0.89, 0.86, 0.85), 'dark_oak': (0.26, 0.17, 0.08), 'oak': (0.64, 0.51, 0.31),
    'spruce': (0.45, 0.34, 0.20), 'birch': (0.75, 0.69, 0.48), 'jungle': (0.63, 0.45, 0.31),
    'acacia': (0.66, 0.35, 0.20), 'mangrove': (0.46, 0.21, 0.21), 'cherry': (0.89, 0.70, 0.68),
    'bamboo': (0.76, 0.68, 0.33), 'crimson': (0.40, 0.20, 0.29), 'warped': (0.17, 0.41, 0.39),
}
WOOD_ORDER = sorted(WOODS, key=len, reverse=True)
BARK = {'birch': (0.85, 0.84, 0.80), 'cherry': (0.21, 0.13, 0.15), 'pale_oak': (0.38, 0.34, 0.32),
        'crimson': (0.36, 0.10, 0.14), 'warped': (0.23, 0.23, 0.30)}

EXACT_COLORS = {
    'stone': (0.49, 0.49, 0.49), 'grass_block': (0.37, 0.62, 0.25), 'dirt': (0.53, 0.38, 0.26),
    'coarse_dirt': (0.47, 0.33, 0.23), 'rooted_dirt': (0.56, 0.41, 0.31), 'podzol': (0.36, 0.25, 0.09),
    'mycelium': (0.44, 0.38, 0.43), 'dirt_path': (0.58, 0.48, 0.26), 'farmland': (0.45, 0.30, 0.18),
    'mud': (0.24, 0.22, 0.24), 'clay': (0.63, 0.65, 0.71), 'gravel': (0.53, 0.50, 0.49),
    'sand': (0.86, 0.81, 0.62), 'red_sand': (0.75, 0.40, 0.13), 'suspicious_sand': (0.86, 0.81, 0.62),
    'cobblestone': (0.47, 0.47, 0.47), 'mossy_cobblestone': (0.43, 0.48, 0.37), 'bedrock': (0.33, 0.33, 0.33),
    'water': (0.20, 0.35, 0.80), 'lava': (0.85, 0.40, 0.10), 'snow_block': (0.97, 0.99, 0.99),
    'powder_snow': (0.97, 0.99, 0.99), 'ice': (0.57, 0.70, 0.98), 'packed_ice': (0.55, 0.71, 0.98),
    'blue_ice': (0.45, 0.63, 0.98), 'andesite': (0.53, 0.53, 0.53), 'diorite': (0.74, 0.74, 0.75),
    'granite': (0.60, 0.42, 0.35), 'tuff': (0.42, 0.43, 0.39), 'calcite': (0.87, 0.88, 0.86),
    'netherrack': (0.38, 0.15, 0.15), 'glowstone': (0.67, 0.53, 0.35), 'soul_sand': (0.32, 0.25, 0.20),
    'soul_soil': (0.30, 0.23, 0.18), 'magma_block': (0.56, 0.25, 0.10), 'obsidian': (0.06, 0.04, 0.10),
    'crying_obsidian': (0.13, 0.04, 0.24), 'end_stone': (0.86, 0.87, 0.62), 'iron_block': (0.86, 0.86, 0.86),
    'gold_block': (0.97, 0.82, 0.25), 'diamond_block': (0.38, 0.86, 0.84), 'emerald_block': (0.16, 0.80, 0.37),
    'lapis_block': (0.12, 0.26, 0.55), 'redstone_block': (0.69, 0.10, 0.03), 'coal_block': (0.06, 0.06, 0.06),
    'netherite_block': (0.26, 0.24, 0.25), 'sea_lantern': (0.67, 0.78, 0.75), 'shroomlight': (0.94, 0.57, 0.27),
    'hay_block': (0.65, 0.54, 0.05), 'pumpkin': (0.78, 0.46, 0.09), 'melon': (0.45, 0.57, 0.12),
    'bookshelf': (0.46, 0.36, 0.22), 'tnt': (0.71, 0.25, 0.17), 'sponge': (0.77, 0.75, 0.29),
    'moss_block': (0.35, 0.43, 0.17), 'dripstone_block': (0.53, 0.42, 0.36), 'basalt': (0.30, 0.30, 0.32),
    'smooth_basalt': (0.28, 0.28, 0.31), 'blackstone': (0.17, 0.15, 0.18), 'amethyst_block': (0.52, 0.38, 0.75),
    'sculk': (0.05, 0.12, 0.15), 'bone_block': (0.82, 0.80, 0.69), 'slime_block': (0.44, 0.75, 0.36),
    'honey_block': (0.98, 0.71, 0.22), 'terracotta': (0.60, 0.37, 0.27), 'purpur_block': (0.66, 0.49, 0.66),
    'prismarine': (0.39, 0.63, 0.57), 'dark_prismarine': (0.20, 0.36, 0.30), 'mud_bricks': (0.54, 0.42, 0.31),
    'packed_mud': (0.56, 0.42, 0.31), 'nether_wart_block': (0.45, 0.02, 0.02), 'warped_wart_block': (0.08, 0.47, 0.47),
    'crimson_nylium': (0.51, 0.12, 0.12), 'warped_nylium': (0.17, 0.45, 0.39),
}

KEYWORD_COLORS = [
    ('deepslate', (0.31, 0.31, 0.33)), ('blackstone', (0.17, 0.15, 0.18)), ('nether_brick', (0.20, 0.10, 0.12)),
    ('end_stone', (0.86, 0.87, 0.62)), ('stone_brick', (0.48, 0.48, 0.48)), ('mud_brick', (0.54, 0.42, 0.31)),
    ('red_sandstone', (0.71, 0.38, 0.12)), ('sandstone', (0.85, 0.80, 0.60)), ('brick', (0.59, 0.35, 0.29)),
    ('quartz', (0.92, 0.89, 0.85)), ('prismarine', (0.39, 0.63, 0.57)), ('purpur', (0.66, 0.49, 0.66)),
    ('oxidized', (0.32, 0.64, 0.52)), ('weathered', (0.42, 0.60, 0.42)), ('exposed', (0.63, 0.48, 0.39)),
    ('copper', (0.75, 0.45, 0.33)), ('andesite', (0.53, 0.53, 0.53)), ('diorite', (0.74, 0.74, 0.75)),
    ('granite', (0.60, 0.42, 0.35)), ('tuff', (0.42, 0.43, 0.39)), ('cobblestone', (0.47, 0.47, 0.47)),
    ('smooth_stone', (0.62, 0.62, 0.62)), ('mushroom', (0.65, 0.45, 0.35)), ('_ore', (0.49, 0.49, 0.49)),
    ('stone', (0.49, 0.49, 0.49)), ('glass', (0.75, 0.85, 0.90)), ('ice', (0.57, 0.70, 0.98)),
    ('iron', (0.75, 0.75, 0.75)), ('furnace', (0.40, 0.40, 0.40)), ('table', (0.50, 0.38, 0.24)),
    ('chest', (0.62, 0.45, 0.20)), ('barrel', (0.52, 0.38, 0.22)), ('snow', (0.97, 0.99, 0.99)),
    ('basalt', (0.30, 0.30, 0.32)), ('sculk', (0.05, 0.12, 0.15)),
]

LEAF_COLORS = {'spruce': (0.24, 0.38, 0.24), 'birch': (0.40, 0.56, 0.25), 'cherry': (0.92, 0.67, 0.78),
               'azalea': (0.36, 0.48, 0.18), 'pale_oak': (0.55, 0.58, 0.52), 'mangrove': (0.40, 0.55, 0.15)}


def block_color(n):
    """liefert (r, g, b, a) fuer einen Blocknamen (ohne Namespace)"""
    if n in EXACT_COLORS:
        c = EXACT_COLORS[n]
        a = 0.65 if n == 'water' else (0.8 if n == 'ice' else 1.0)
        return c + (a,)
    if n.endswith('_leaves'):
        for k, c in LEAF_COLORS.items():
            if k in n:
                return c + (1.0,)
        return (0.28, 0.52, 0.17, 1.0)
    for d in DYE_ORDER:
        if n.startswith(d + '_'):
            r, g, b = DYES[d]
            if 'stained_glass' in n:
                return (r, g, b, 0.45)
            if 'terracotta' in n:
                return (0.35 + r * 0.4, 0.25 + g * 0.35, 0.2 + b * 0.35, 1.0)
            if 'powder' in n:
                return (min(1, r * 0.85 + 0.15), min(1, g * 0.85 + 0.15), min(1, b * 0.85 + 0.15), 1.0)
            return (r, g, b, 1.0)
    for w in WOOD_ORDER:
        if n.startswith(w + '_') or n.startswith('stripped_' + w + '_'):
            base = WOODS[w]
            if any(k in n for k in ('_log', '_wood', '_stem', '_hyphae')) and not n.startswith('stripped_'):
                b = BARK.get(w)
                return (b if b else tuple(x * 0.6 for x in base)) + (1.0,)
            return base + (1.0,)
    for k, c in KEYWORD_COLORS:
        if k in n:
            return c + ((0.35,) if k == 'glass' else (1.0,))
    h = hashlib.md5(n.encode()).digest()   # unbekannter Block: stabile, gedeckte Farbe
    return (0.35 + h[0] / 640, 0.35 + h[1] / 640, 0.35 + h[2] / 640, 1.0)


# =============================================================================
# Texturen aus dem Minecraft-Client (.jar)
# =============================================================================

GRASS_TINT = (0.55, 0.77, 0.34)
FOLIAGE_TINT = (0.47, 0.67, 0.19)
TEX_SPECIAL = {
    'grass_block': ('grass_block_top', 'grass_block_side', 'dirt'),
    'podzol': ('podzol_top', 'podzol_side', 'dirt'),
    'mycelium': ('mycelium_top', 'mycelium_side', 'dirt'),
    'dirt_path': ('dirt_path_top', 'dirt_path_side', 'dirt'),
    'farmland': ('farmland', 'dirt', 'dirt'),
    'snow_block': ('snow', 'snow', 'snow'),
    'crimson_nylium': ('crimson_nylium', 'crimson_nylium_side', 'netherrack'),
    'warped_nylium': ('warped_nylium', 'warped_nylium_side', 'netherrack'),
    'sandstone': ('sandstone_top', 'sandstone', 'sandstone_bottom'),
    'red_sandstone': ('red_sandstone_top', 'red_sandstone', 'red_sandstone_bottom'),
    'smooth_sandstone': ('sandstone_top',) * 3,
    'smooth_red_sandstone': ('red_sandstone_top',) * 3,
    'quartz_block': ('quartz_block_top', 'quartz_block_side', 'quartz_block_bottom'),
    'quartz': ('quartz_block_top', 'quartz_block_side', 'quartz_block_bottom'),
    'smooth_quartz': ('quartz_block_bottom',) * 3,
    'pumpkin': ('pumpkin_top', 'pumpkin_side', 'pumpkin_top'),
    'carved_pumpkin': ('pumpkin_top', 'carved_pumpkin', 'pumpkin_top'),
    'jack_o_lantern': ('pumpkin_top', 'jack_o_lantern', 'pumpkin_top'),
    'melon': ('melon_top', 'melon_side', 'melon_top'),
    'bookshelf': ('oak_planks', 'bookshelf', 'oak_planks'),
    'crafting_table': ('crafting_table_top', 'crafting_table_side', 'oak_planks'),
    'furnace': ('furnace_top', 'furnace_side', 'furnace_top'),
    'blast_furnace': ('blast_furnace_top', 'blast_furnace_side', 'blast_furnace_top'),
    'smoker': ('smoker_top', 'smoker_side', 'smoker_bottom'),
    'petrified_oak': ('oak_planks',) * 3,
    'water': None, 'lava': None,
}


def find_minecraft_jar():
    base = os.path.join(os.environ.get('APPDATA', ''), '.minecraft', 'versions')
    best = None
    try:
        for v in os.listdir(base):
            jar = os.path.join(base, v, v + '.jar')
            if os.path.isfile(jar):
                t = os.path.getmtime(jar)
                if best is None or t > best[0]:
                    best = (t, jar)
    except OSError:
        pass
    return best[1] if best else ''


def find_saves_dir():
    """Sucht den ueblichen Minecraft-saves-Ordner."""
    app = os.environ.get('APPDATA', '')
    for rel in (os.path.join('.minecraft', 'saves'),
                os.path.join('PrismLauncher', 'instances'),
                os.path.join('MultiMC', 'instances')):
        p = os.path.join(app, rel)
        if os.path.isdir(p):
            return p
    return os.path.expanduser('~')


def find_thezone_custom_maps():
    """Sucht den custom_maps-Ordner von The Zone FPV in Steam-Bibliotheken."""
    libs = [
        r'C:\Program Files (x86)\Steam\steamapps',
        r'C:\Program Files\Steam\steamapps',
    ]
    for base in libs[:]:
        vdf = os.path.join(base, 'libraryfolders.vdf')
        if os.path.isfile(vdf):
            try:
                with open(vdf, 'r', encoding='utf-8', errors='replace') as f:
                    for line in f:
                        if '"path"' in line:
                            parts = line.split('"')
                            if len(parts) >= 4:
                                libs.append(os.path.join(parts[3].replace('\\\\', '\\'), 'steamapps'))
            except OSError:
                pass
    for letter in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
        for sub in ('SteamLibrary', os.path.join('Spiele', 'SteamLibrary'),
                    os.path.join('Games', 'SteamLibrary')):
            libs.append(os.path.join(letter + ':\\', sub, 'steamapps'))
    seen = set()
    for sa in libs:
        norm = os.path.normcase(os.path.abspath(sa))
        if norm in seen:
            continue
        seen.add(norm)
        try:
            game_dir = os.path.join(sa, 'common', 'The Zone FPV')
            cm = os.path.join(game_dir, 'custom_maps')
            if os.path.isdir(cm):
                return cm
            if os.path.isdir(game_dir):
                return cm
        except OSError:
            pass
    return ''


def inspect_world_dir(path, dim='overworld'):
    """Prueft einen Welt-Ordner -> (bereinigter_pfad, status, detail).

    status: 'ok' | 'sub_region' | 'is_saves_root' | 'not_found' | 'invalid_world' | 'no_regions'
    """
    p = (path or '').strip().strip('"')
    if not p:
        return p, 'not_found', ''
    if os.path.basename(os.path.normpath(p)).lower() == 'level.dat':
        p = os.path.dirname(p)
    if not os.path.isdir(p):
        return p, 'not_found', ''

    base_l = os.path.basename(os.path.normpath(p)).lower()
    if base_l == 'region':
        try:
            if any(f.endswith('.mca') for f in os.listdir(p)):
                parent = os.path.dirname(os.path.normpath(p))
                p_base = os.path.basename(parent).lower()
                if p_base in ('dim-1', 'dim1'):
                    parent = os.path.dirname(parent)
                return parent, 'sub_region', parent
        except OSError:
            pass

    def _find_child_worlds(folder):
        found = []
        try:
            with os.scandir(folder) as it:
                for e in it:
                    if e.is_dir() and os.path.isfile(os.path.join(e.path, 'level.dat')):
                        found.append(e.name)
        except OSError:
            pass
        return sorted(found)

    try:
        with World(p, dim) as w:
            regs = w.regions()
            if regs:
                return p, 'ok', len(regs)
            cw = _find_child_worlds(p)
            if cw:
                return p, 'is_saves_root', ', '.join(cw[:4])
            return p, 'no_regions', dim
    except FileNotFoundError:
        cw = _find_child_worlds(p)
        if cw:
            return p, 'is_saves_root', ', '.join(cw[:4])
        return p, 'invalid_world', p


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)


def tint_png(png_bytes, tint):
    """Multipliziert RGB-Pixel eines PNG mit (tr, tg, tb) und liefert 8-Bit RGBA-PNG."""
    if tint == (1.0, 1.0, 1.0) or not png_bytes.startswith(b'\x89PNG\r\n\x1a\n'):
        return png_bytes
    pos = 8
    w = h = bd = ct = 0
    plte = []
    trns = None
    idats = []
    n_bytes = len(png_bytes)
    while pos + 12 <= n_bytes:
        ln, ctype = struct.unpack_from('>I4s', png_bytes, pos)
        cdata = png_bytes[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if ctype == b'IHDR' and len(cdata) >= 13:
            w, h, bd, ct, comp, filt, inter = struct.unpack('>IIBBBBB', cdata[:13])
            if comp != 0 or filt != 0 or inter != 0 or bd not in (1, 2, 4, 8) or ct not in (0, 2, 3, 4, 6):
                return png_bytes
        elif ctype == b'PLTE':
            plte = [(cdata[i], cdata[i + 1], cdata[i + 2]) for i in range(0, len(cdata) - (len(cdata) % 3), 3)]
        elif ctype == b'tRNS':
            trns = cdata
        elif ctype == b'IDAT':
            idats.append(cdata)
        elif ctype == b'IEND':
            break
    if w <= 0 or h <= 0 or not idats:
        return png_bytes
    try:
        raw = zlib.decompress(b''.join(idats))
    except zlib.error:
        return png_bytes

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    bpp_bits = bd * channels
    fbpp = max(1, (bpp_bits + 7) // 8)
    stride = (w * bpp_bits + 7) // 8
    if len(raw) < h * (1 + stride):
        return png_bytes

    tr_, tg_, tb_ = tint
    max_g = (1 << bd) - 1
    per_b = 8 // bd
    t_gray = struct.unpack_from('>H', trns, 0)[0] if (ct == 0 and trns and len(trns) >= 2) else None
    t_rgb = struct.unpack_from('>HHH', trns, 0) if (ct == 2 and trns and len(trns) >= 6) else None

    prev = bytearray(stride)
    recon = bytearray(stride)
    out_raw = bytearray(h * (1 + w * 4))
    step_row = 1 + stride

    for y in range(h):
        ro = y * step_row
        flt = raw[ro]
        src = raw[ro + 1:ro + step_row]
        if flt == 0:
            recon[:] = src
        elif flt == 1:
            for i in range(stride):
                recon[i] = (src[i] + (recon[i - fbpp] if i >= fbpp else 0)) & 0xFF
        elif flt == 2:
            for i in range(stride):
                recon[i] = (src[i] + prev[i]) & 0xFF
        elif flt == 3:
            for i in range(stride):
                a = recon[i - fbpp] if i >= fbpp else 0
                recon[i] = (src[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif flt == 4:
            for i in range(stride):
                a = recon[i - fbpp] if i >= fbpp else 0
                b = prev[i]
                c = prev[i - fbpp] if i >= fbpp else 0
                recon[i] = (src[i] + _paeth(a, b, c)) & 0xFF
        else:
            return png_bytes
        prev[:] = recon

        if bd == 8:
            samp = recon
        else:
            total_s = w * channels
            samp = [(recon[si // per_b] >> (8 - bd * (1 + (si % per_b)))) & max_g for si in range(total_s)]

        dst = y * (1 + w * 4) + 1
        for x in range(w):
            if ct == 0:
                v = samp[x]
                g8 = v if bd == 8 else (v * 255 // max_g)
                r = g = b = g8
                a = 0 if (t_gray is not None and v == t_gray) else 255
            elif ct == 2:
                r, g, b = samp[x * 3], samp[x * 3 + 1], samp[x * 3 + 2]
                a = 0 if (t_rgb is not None and (r, g, b) == t_rgb) else 255
            elif ct == 3:
                pi = samp[x]
                r, g, b = plte[pi] if pi < len(plte) else (0, 0, 0)
                a = trns[pi] if (trns and pi < len(trns)) else 255
            elif ct == 4:
                gv, av = samp[x * 2], samp[x * 2 + 1]
                r = g = b = gv if bd == 8 else (gv * 255 // max_g)
                a = av if bd == 8 else (av * 255 // max_g)
            else:
                r, g, b, a = samp[x * 4], samp[x * 4 + 1], samp[x * 4 + 2], samp[x * 4 + 3]

            rr = int(r * tr_ + 0.5)
            gg = int(g * tg_ + 0.5)
            bb = int(b * tb_ + 0.5)
            dj = dst + x * 4
            out_raw[dj] = 255 if rr > 255 else (0 if rr < 0 else rr)
            out_raw[dj + 1] = 255 if gg > 255 else (0 if gg < 0 else gg)
            out_raw[dj + 2] = 255 if bb > 255 else (0 if bb < 0 else bb)
            out_raw[dj + 3] = a

    def _chunk(ctype, data):
        return struct.pack('>I', len(data)) + ctype + data + struct.pack('>I', zlib.crc32(ctype + data) & 0xFFFFFFFF)

    return (b'\x89PNG\r\n\x1a\n'
            + _chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + _chunk(b'IDAT', zlib.compress(bytes(out_raw), 6))
            + _chunk(b'IEND', b''))


_LEGACY_TEX = {
    'grass_block_top': 'grass_top',
    'grass_block_side': 'grass_side',
    'dirt_path_top': 'grass_path_top',
    'dirt_path_side': 'grass_path_side',
    'podzol_top': 'dirt_podzol_top',
    'podzol_side': 'dirt_podzol_side',
    'bricks': 'brick',
    'nether_bricks': 'nether_brick',
    'red_nether_bricks': 'red_nether_brick',
    'stone_bricks': 'stonebrick',
    'mossy_stone_bricks': 'stonebrick_mossy',
    'cracked_stone_bricks': 'stonebrick_cracked',
    'chiseled_stone_bricks': 'stonebrick_carved',
    'smooth_stone': 'stone_slab_top',
    'smooth_stone_slab_side': 'stone_slab_side',
    'sandstone': 'sandstone_normal',
    'red_sandstone': 'red_sandstone_normal',
    'terracotta': 'hardened_clay',
    'cobweb': 'web',
    'magma_block': 'magma',
    'end_stone_bricks': 'end_bricks',
    'granite': 'stone_granite',
    'polished_granite': 'stone_granite_smooth',
    'diorite': 'stone_diorite',
    'polished_diorite': 'stone_diorite_smooth',
    'andesite': 'stone_andesite',
    'polished_andesite': 'stone_andesite_smooth',
    'slime_block': 'slime',
}


def _legacy_tex_candidates(tex):
    """Uebersetzt moderne 1.13+ Texturnamen fuer aeltere 1.6-1.12 .jar-Archive."""
    cands = []
    if tex in _LEGACY_TEX:
        cands.append(_LEGACY_TEX[tex])
    for w in _W6:
        w2 = 'big_oak' if w == 'dark_oak' else w
        if tex == w + '_planks':
            cands.append('planks_' + w2)
        elif tex == w + '_log':
            cands.append('log_' + w2)
        elif tex == w + '_log_top':
            cands.append('log_' + w2 + '_top')
        elif tex == w + '_leaves':
            cands.append('leaves_' + w2)
    for c in COLORS16:
        c2 = 'silver' if c == 'light_gray' else c
        if tex == c + '_wool':
            cands.append('wool_colored_' + c2)
        elif tex == c + '_terracotta':
            cands.append('hardened_clay_stained_' + c2)
        elif tex == c + '_stained_glass':
            cands.append('glass_' + c2)
        elif tex == c + '_concrete':
            cands.append('concrete_' + c2)
        elif tex == c + '_concrete_powder':
            cands.append('concrete_powder_' + c2)
    return tuple(cands)


class TextureSource:
    def __init__(self, jar_path):
        self.zip = zipfile.ZipFile(jar_path)
        self.names = set(self.zip.namelist())
        self.cache = {}
        self.tinted = {}

    def _get(self, tex):
        p = 'assets/minecraft/textures/block/%s.png' % tex
        if p in self.names and (p + '.mcmeta') not in self.names:  # animierte Texturen -> Farbe
            if tex not in self.cache:
                self.cache[tex] = self.zip.read(p)
            return tex
        for leg in (tex,) + _legacy_tex_candidates(tex):
            lp = 'assets/minecraft/textures/blocks/%s.png' % leg
            if lp in self.names and (lp + '.mcmeta') not in self.names:
                if leg not in self.cache:
                    self.cache[leg] = self.zip.read(lp)
                return leg
        return None

    def lookup(self, n, fk):
        """liefert (texturname, png-bytes, tint) oder None"""
        base = n
        if base.startswith('waxed_'):
            base = base[6:]
        stripped = False
        for suf in ('_stairs', '_slab', '_wall', '_fence_gate', '_fence'):
            if base.endswith(suf):
                base = base[:-len(suf)]
                stripped = True
                break
        if base.endswith('_wood'):
            base = base[:-5] + '_log'
            fk = 1
        elif base.endswith('_hyphae'):
            base = base[:-7] + '_stem'
            fk = 1
        if base in TEX_SPECIAL:
            sp = TEX_SPECIAL[base]
            if sp is None:
                return None
            cands = [sp[fk]]
        else:
            names = [base]
            if stripped:
                names += [base + '_planks', base + 's', base + '_block']
            cands = []
            for nm in names:
                if fk == 0:
                    cands += [nm + '_top', nm]
                elif fk == 1:
                    cands += [nm + '_side', nm, nm + '_front']
                else:
                    cands += [nm + '_bottom', nm + '_top', nm]
        for c in cands:
            t = self._get(c)
            if t:
                tint = (1.0, 1.0, 1.0)
                if t in ('grass_block_top', 'grass_top'):
                    tint = GRASS_TINT
                elif (t.endswith('_leaves') or t.startswith('leaves_')) and not any(k in t for k in ('cherry', 'azalea', 'pale_oak')):
                    tint = {'spruce_leaves': (0.38, 0.6, 0.38), 'leaves_spruce': (0.38, 0.6, 0.38),
                            'birch_leaves': (0.5, 0.65, 0.33), 'leaves_birch': (0.5, 0.65, 0.33)}.get(t, FOLIAGE_TINT)
                png = self.cache[t]
                if tint != (1.0, 1.0, 1.0):
                    tkey = (t, tint)
                    if tkey not in self.tinted:
                        self.tinted[tkey] = tint_png(png, tint)
                    png = self.tinted[tkey]
                    t = '%s__%02x%02x%02x' % (t, int(tint[0] * 255), int(tint[1] * 255), int(tint[2] * 255))
                    tint = (1.0, 1.0, 1.0)
                return t, png, tint
        return None


# =============================================================================
# Konvertierung
# =============================================================================

def player_position(world_path):
    try:
        d = read_nbt_file(os.path.join(world_path, 'level.dat'))['Data']
    except Exception:
        return None
    pl = d.get('Player')
    if pl and 'Pos' in pl:
        x, y, z = pl['Pos']
        return int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
    if 'SpawnX' in d:
        return d['SpawnX'], d.get('SpawnY', 64), d['SpawnZ']
    return None


def surface_range(world, x1, z1, x2, z2, shape='rect'):
    """Bestimmt (min, max) Oberflaechenhoehe ueber die Heightmaps der Chunks."""
    lo, hi = None, None
    wcx = (x1 + x2 + 1) * 0.5
    wcz = (z1 + z2 + 1) * 0.5
    mrx = max(0.5, (x2 - x1 + 1) * 0.5)
    mrz = max(0.5, (z2 - z1 + 1) * 0.5)
    is_round = (shape == 'round')

    def inside(wx, wz):
        if not is_round:
            return True
        return ((wx + 0.5 - wcx) / mrx) ** 2 + ((wz + 0.5 - wcz) / mrz) ** 2 <= 1.0

    by_reg = defaultdict(list)
    for cx in range(x1 >> 4, (x2 >> 4) + 1):
        for cz in range(z1 >> 4, (z2 >> 4) + 1):
            if is_round:
                qx = min(max(wcx, cx * 16), cx * 16 + 16)
                qz = min(max(wcz, cz * 16), cz * 16 + 16)
                if ((qx - wcx) / mrx) ** 2 + ((qz - wcz) / mrz) ** 2 > 1.02:
                    continue
            by_reg[(cx >> 5, cz >> 5)].append((cx, cz))

    scanned = 0
    for (rx, rz), ccoords in sorted(by_reg.items()):
        reg_data = world.read_region_bytes(rx, rz)
        if not reg_data:
            continue
        for cx, cz in ccoords:
            scanned += 1
            if (scanned & 15) == 0:
                time.sleep(0)
            try:
                nbt = world.chunk_from_bytes(reg_data, cx, cz, heightmaps_only=True)
            except Exception:
                continue
            if not nbt:
                continue
            hm = chunk_heightmaps(nbt)
            ws = hm.get('WORLD_SURFACE')
            fl = hm.get('OCEAN_FLOOR') or ws
            if not ws:
                old = nbt.get('Level', {}).get('HeightMap')
                if old and len(old) == 256:   # bis 1.12: int-Array, Wert = erster Luftblock
                    for z in range(16):
                        wz = cz * 16 + z
                        if wz < z1 or wz > z2:
                            continue
                        for x in range(16):
                            wx = cx * 16 + x
                            if wx < x1 or wx > x2 or not inside(wx, wz):
                                continue
                            t = old[z * 16 + x] - 1
                            hi = t if hi is None else max(hi, t)
                            lo = t if lo is None else min(lo, t)
                continue
            dv = nbt.get('DataVersion', 0)
            miny = -64 if (world.dim == 'overworld' and dv >= 2825) else 0
            span = dv < 2529
            top = unpack_longs(ws, 256, span)
            flo = unpack_longs(fl, 256, span)
            for z in range(16):
                wz = cz * 16 + z
                if wz < z1 or wz > z2:
                    continue
                for x in range(16):
                    wx = cx * 16 + x
                    if wx < x1 or wx > x2 or not inside(wx, wz):
                        continue
                    t = top[z * 16 + x] + miny - 1
                    f = flo[z * 16 + x] + miny - 1
                    hi = t if hi is None else max(hi, t)
                    lo = f if lo is None else min(lo, f)
    return lo, hi


# =============================================================================
# Top-Down Vorschau
# =============================================================================

_PREVIEW_RGB = {'water': (46, 94, 205), 'lava': (230, 95, 22)}


def preview_rgb(name):
    """Liefert gecachtes (r, g, b) 0..255 fuer einen Blocknamen."""
    c = _PREVIEW_RGB.get(name)
    if c is None:
        r, g, b, _ = block_color(name)
        c = (max(0, min(255, int(r * 255))),
             max(0, min(255, int(g * 255))),
             max(0, min(255, int(b * 255))))
        _PREVIEW_RGB[name] = c
    return c


def is_preview_skipped(name, water=True):
    return is_skipped(name) or name == 'bubble_column' or (name == 'water' and not water)


def _chunk_sec_source(nbt):
    if 'sections' in nbt:
        return nbt['sections'], True, nbt.get('DataVersion', 0) < 2529
    if 'Level' in nbt:
        return nbt['Level'].get('Sections', []), False, nbt.get('DataVersion', 0) < 2529
    return (), False, False


def _leg_rgb(b, meta, extra, water, cache):
    key = (b << 4) | meta
    if key in cache:
        return cache[key]
    nm = short(legacy_name(b, meta, extra))
    res = None if is_preview_skipped(nm, water) else preview_rgb(nm)
    cache[key] = res
    return res


def chunk_topdown_tile(nbt, dim='overworld', water=True, extra=None, ymin=None, ymax=None, leg_cache=None):
    """Extrahiert 16x16 Oberflaechenfarben (768 Bytes) und Hoehen (256 signed shorts) eines Chunks."""
    rgb = bytearray(768)
    heights = array('h', [-32768] * 256)
    raw_secs, is_118, spanning = _chunk_sec_source(nbt)
    if not raw_secs:
        return bytes(rgb), heights

    if leg_cache is None:
        leg_cache = {}
    peel_roof = (dim == 'nether' and ymax is None)
    y_hi_cap = 126 if peel_roof else ymax
    seen_air = bytearray(256) if peel_roof else None
    fallback = [None] * 256 if peel_roof else None
    rem = 256

    for s in sorted(raw_secs, key=lambda sec: sec.get('Y', 0), reverse=True):
        if rem == 0:
            break
        sy = s.get('Y', 0)
        by0 = sy * 16
        if y_hi_cap is not None and by0 > y_hi_cap:
            continue
        if ymin is not None and by0 + 15 < ymin:
            break
        ly_hi = 15 if y_hi_cap is None else min(15, y_hi_cap - by0)
        ly_lo = 0 if ymin is None else max(0, ymin - by0)
        if ly_lo > ly_hi:
            continue

        if is_118:
            bs = s.get('block_states')
            if not bs or 'palette' not in bs:
                continue
            raw_pal = bs['palette']
            data = bs.get('data')
        elif 'Palette' in s:
            raw_pal = s['Palette']
            data = s.get('BlockStates')
        elif 'Blocks' in s:
            bl = s['Blocks']
            add = s.get('Add')
            if add is None and bl == _ZERO_4096:
                if peel_roof:
                    for col in range(256):
                        if heights[col] == -32768:
                            seen_air[col] = 1
                continue
            dt = s.get('Data') or bytes(2048)
            for col in range(256):
                if heights[col] != -32768:
                    continue
                for ly in range(ly_hi, ly_lo - 1, -1):
                    idx = (ly << 8) | col
                    b = bl[idx] & 0xFF
                    if add is not None:
                        a = add[idx >> 1]
                        b |= ((a >> 4) if (idx & 1) else (a & 15)) << 8
                    if b == 0:
                        if peel_roof:
                            seen_air[col] = 1
                        continue
                    d = dt[idx >> 1]
                    meta = (d >> 4) if (idx & 1) else (d & 15)
                    c = _leg_rgb(b, meta, extra, water, leg_cache)
                    if c is None:
                        if peel_roof:
                            seen_air[col] = 1
                    else:
                        if peel_roof and not seen_air[col]:
                            if fallback[col] is None:
                                fallback[col] = (by0 + ly, c)
                        else:
                            heights[col] = by0 + ly
                            j = col * 3
                            rgb[j], rgb[j + 1], rgb[j + 2] = c
                            rem -= 1
                            break
            continue
        else:
            continue

        if len(raw_pal) == 1:
            nm0 = short(raw_pal[0].get('Name', 'minecraft:air'))
            if is_preview_skipped(nm0, water):
                if peel_roof:
                    for col in range(256):
                        if heights[col] == -32768:
                            seen_air[col] = 1
                continue
            c = preview_rgb(nm0)
            top_y = by0 + ly_hi
            for col in range(256):
                if heights[col] == -32768:
                    if peel_roof and not seen_air[col]:
                        if fallback[col] is None:
                            fallback[col] = (top_y, c)
                    else:
                        heights[col] = top_y
                        j = col * 3
                        rgb[j], rgb[j + 1], rgb[j + 2] = c
                        rem -= 1
            continue

        pal_names = [short(e.get('Name', 'minecraft:air')) for e in raw_pal]
        pskip = [is_preview_skipped(nm, water) for nm in pal_names]
        if all(pskip):
            if peel_roof:
                for col in range(256):
                    if heights[col] == -32768:
                        seen_air[col] = 1
            continue

        if not data:
            c = preview_rgb(pal_names[0])
            top_y = by0 + ly_hi
            for col in range(256):
                if heights[col] == -32768:
                    if peel_roof and not seen_air[col]:
                        if fallback[col] is None:
                            fallback[col] = (top_y, c)
                    else:
                        heights[col] = top_y
                        j = col * 3
                        rgb[j], rgb[j + 1], rgb[j + 2] = c
                        rem -= 1
            continue

        prgb = [None if pskip[i] else preview_rgb(pal_names[i]) for i in range(len(pal_names))]
        plen = len(prgb)
        if rem <= 48:
            n_longs = len(data)
            if spanning:
                bits = n_longs * 64 // 4096
                bmask = (1 << bits) - 1
                for col in range(256):
                    if heights[col] != -32768:
                        continue
                    for ly in range(ly_hi, ly_lo - 1, -1):
                        if bits <= 0:
                            p = 0
                        else:
                            bo = ((ly << 8) | col) * bits
                            li = bo >> 6
                            if li >= n_longs:
                                p = 0
                            else:
                                sh = bo & 63
                                v = data[li] >> sh
                                if sh + bits > 64 and li + 1 < n_longs:
                                    v |= data[li + 1] << (64 - sh)
                                p = v & bmask
                        c = prgb[p] if p < plen else None
                        if c is None:
                            if peel_roof:
                                seen_air[col] = 1
                        else:
                            if peel_roof and not seen_air[col]:
                                if fallback[col] is None:
                                    fallback[col] = (by0 + ly, c)
                            else:
                                heights[col] = by0 + ly
                                j = col * 3
                                rgb[j], rgb[j + 1], rgb[j + 2] = c
                                rem -= 1
                                break
            else:
                per = -(-4096 // n_longs)
                bits = 64 // per
                bmask = (1 << bits) - 1
                for col in range(256):
                    if heights[col] != -32768:
                        continue
                    for ly in range(ly_hi, ly_lo - 1, -1):
                        li, pos = divmod((ly << 8) | col, per)
                        p = (data[li] >> (pos * bits)) & bmask if li < n_longs else 0
                        c = prgb[p] if p < plen else None
                        if c is None:
                            if peel_roof:
                                seen_air[col] = 1
                        else:
                            if peel_roof and not seen_air[col]:
                                if fallback[col] is None:
                                    fallback[col] = (by0 + ly, c)
                            else:
                                heights[col] = by0 + ly
                                j = col * 3
                                rgb[j], rgb[j + 1], rgb[j + 2] = c
                                rem -= 1
                                break
        else:
            idx_arr = unpack_longs(data, 4096, spanning)
            for col in range(256):
                if heights[col] != -32768:
                    continue
                for ly in range(ly_hi, ly_lo - 1, -1):
                    p = idx_arr[(ly << 8) | col]
                    c = prgb[p] if p < plen else None
                    if c is None:
                        if peel_roof:
                            seen_air[col] = 1
                    else:
                        if peel_roof and not seen_air[col]:
                            if fallback[col] is None:
                                fallback[col] = (by0 + ly, c)
                        else:
                            heights[col] = by0 + ly
                            j = col * 3
                            rgb[j], rgb[j + 1], rgb[j + 2] = c
                            rem -= 1
                            break

    if peel_roof and rem > 0:
        for col in range(256):
            if heights[col] == -32768 and fallback[col] is not None:
                hy, c = fallback[col]
                heights[col] = hy
                j = col * 3
                rgb[j], rgb[j + 1], rgb[j + 2] = c
    return bytes(rgb), heights


def chunk_topdown_cols(nbt, cols, dim='overworld', water=True, extra=None, ymin=None, ymax=None, leg_cache=None):
    """Extrahiert gezielt mehrere Block-Saeulen [(lx, lz), ...] aus einem Chunk."""
    raw_secs, is_118, spanning = _chunk_sec_source(nbt)
    if not raw_secs:
        return {(lx, lz): (0, 0, 0, -32768) for lx, lz in cols}

    if leg_cache is None:
        leg_cache = {}
    pending = list({((lz & 15) << 4) | (lx & 15) for lx, lz in cols})
    peel_roof = (dim == 'nether' and ymax is None)
    y_hi_cap = 126 if peel_roof else ymax
    seen_air = set()
    fallback = {}
    res = {}

    for s in sorted(raw_secs, key=lambda sec: sec.get('Y', 0), reverse=True):
        if not pending:
            break
        sy = s.get('Y', 0)
        by0 = sy * 16
        if y_hi_cap is not None and by0 > y_hi_cap:
            continue
        if ymin is not None and by0 + 15 < ymin:
            break
        ly_hi = 15 if y_hi_cap is None else min(15, y_hi_cap - by0)
        ly_lo = 0 if ymin is None else max(0, ymin - by0)
        if ly_lo > ly_hi:
            continue

        if is_118:
            bs = s.get('block_states')
            if not bs or 'palette' not in bs:
                continue
            raw_pal = bs['palette']
            data = bs.get('data')
        elif 'Palette' in s:
            raw_pal = s['Palette']
            data = s.get('BlockStates')
        elif 'Blocks' in s:
            bl = s['Blocks']
            add = s.get('Add')
            if add is None and bl == _ZERO_4096:
                if peel_roof:
                    seen_air.update(pending)
                continue
            dt = s.get('Data') or bytes(2048)
            next_p = []
            for col in pending:
                done = False
                for ly in range(ly_hi, ly_lo - 1, -1):
                    idx = (ly << 8) | col
                    b = bl[idx] & 0xFF
                    if add is not None:
                        a = add[idx >> 1]
                        b |= ((a >> 4) if (idx & 1) else (a & 15)) << 8
                    if b == 0:
                        if peel_roof:
                            seen_air.add(col)
                        continue
                    d = dt[idx >> 1]
                    meta = (d >> 4) if (idx & 1) else (d & 15)
                    c = _leg_rgb(b, meta, extra, water, leg_cache)
                    if c is None:
                        if peel_roof:
                            seen_air.add(col)
                    else:
                        if peel_roof and col not in seen_air:
                            if col not in fallback:
                                fallback[col] = (c[0], c[1], c[2], by0 + ly)
                        else:
                            res[col] = (c[0], c[1], c[2], by0 + ly)
                            done = True
                            break
                if not done:
                    next_p.append(col)
            pending = next_p
            continue
        else:
            continue

        if len(raw_pal) == 1:
            nm0 = short(raw_pal[0].get('Name', 'minecraft:air'))
            if is_preview_skipped(nm0, water):
                if peel_roof:
                    seen_air.update(pending)
                continue
            c = preview_rgb(nm0)
            top_y = by0 + ly_hi
            next_p = []
            for col in pending:
                if peel_roof and col not in seen_air:
                    if col not in fallback:
                        fallback[col] = (c[0], c[1], c[2], top_y)
                    next_p.append(col)
                else:
                    res[col] = (c[0], c[1], c[2], top_y)
            pending = next_p
            continue

        pal_names = [short(e.get('Name', 'minecraft:air')) for e in raw_pal]
        pskip = [is_preview_skipped(nm, water) for nm in pal_names]
        if all(pskip):
            if peel_roof:
                seen_air.update(pending)
            continue
        if not data:
            c = preview_rgb(pal_names[0])
            top_y = by0 + ly_hi
            next_p = []
            for col in pending:
                if peel_roof and col not in seen_air:
                    if col not in fallback:
                        fallback[col] = (c[0], c[1], c[2], top_y)
                    next_p.append(col)
                else:
                    res[col] = (c[0], c[1], c[2], top_y)
            pending = next_p
            continue

        prgb = [None if pskip[i] else preview_rgb(pal_names[i]) for i in range(len(pal_names))]
        plen = len(prgb)
        n_longs = len(data)
        next_p = []
        if spanning:
            bits = n_longs * 64 // 4096
            bmask = (1 << bits) - 1
            for col in pending:
                done = False
                for ly in range(ly_hi, ly_lo - 1, -1):
                    if bits <= 0:
                        p = 0
                    else:
                        bo = ((ly << 8) | col) * bits
                        li = bo >> 6
                        if li >= n_longs:
                            p = 0
                        else:
                            sh = bo & 63
                            v = data[li] >> sh
                            if sh + bits > 64 and li + 1 < n_longs:
                                v |= data[li + 1] << (64 - sh)
                            p = v & bmask
                    c = prgb[p] if p < plen else None
                    if c is None:
                        if peel_roof:
                            seen_air.add(col)
                    else:
                        if peel_roof and col not in seen_air:
                            if col not in fallback:
                                fallback[col] = (c[0], c[1], c[2], by0 + ly)
                        else:
                            res[col] = (c[0], c[1], c[2], by0 + ly)
                            done = True
                            break
                if not done:
                    next_p.append(col)
        else:
            per = -(-4096 // n_longs)
            bits = 64 // per
            bmask = (1 << bits) - 1
            for col in pending:
                done = False
                for ly in range(ly_hi, ly_lo - 1, -1):
                    li, pos = divmod((ly << 8) | col, per)
                    p = (data[li] >> (pos * bits)) & bmask if li < n_longs else 0
                    c = prgb[p] if p < plen else None
                    if c is None:
                        if peel_roof:
                            seen_air.add(col)
                    else:
                        if peel_roof and col not in seen_air:
                            if col not in fallback:
                                fallback[col] = (c[0], c[1], c[2], by0 + ly)
                        else:
                            res[col] = (c[0], c[1], c[2], by0 + ly)
                            done = True
                            break
                if not done:
                    next_p.append(col)
        pending = next_p

    for col in pending:
        res[col] = fallback.get(col, (0, 0, 0, -32768))
    return {(lx, lz): res[((lz & 15) << 4) | (lx & 15)] for lx, lz in cols}


def chunk_topdown_single(nbt, lx, lz, dim='overworld', water=True, extra=None, ymin=None, ymax=None, leg_cache=None):
    """Extrahiert genau eine Block-Saeule (lx, lz) aus einem Chunk -> (r, g, b, y)."""
    return chunk_topdown_cols(nbt, [(lx, lz)], dim, water, extra, ymin, ymax, leg_cache)[(lx, lz)]


_SPARSE_THRESHOLD = 3.0


def _trim_cache(cache, limit=32000, keep=None):
    if len(cache) <= limit:
        return
    target = (limit * 3) // 4
    for k in list(cache.keys()):
        if len(cache) <= target:
            break
        if keep and k in keep:
            continue
        cache.pop(k, None)


def _assemble_topdown_ppm(rw, rh, x_cols, z_rows, bpp, pixel_step, reg_set, world,
                          tile_cache, col_cache, sparse_mode, fallback=None):
    rgb_buf = bytearray(rw * rh * 3)
    h_grid = array('h', [-32768] * (rw * rh))
    atten = 1.0 / max(1.0, (bpp * pixel_step) ** 0.35)
    t_get = tile_cache.get
    c_get = col_cache.get
    has_chunk = world.has_chunk
    if fallback is not None:
        f_rw, f_rh, f_step, f_rgb = fallback
        fx_map = [min(f_rw - 1, (ix * pixel_step) // f_step) for ix in range(rw)]
        fy_map = [min(f_rh - 1, (iy * pixel_step) // f_step) for iy in range(rh)]
    else:
        fx_map = fy_map = f_rgb = None
        f_rw = 0

    for iy, (cz, lz, rz) in enumerate(z_rows):
        row_off = iy * rw
        fy_off = fy_map[iy] * f_rw if fy_map is not None else 0
        for ix, (cx, lx, rx) in enumerate(x_cols):
            idx = row_off + ix
            j = idx * 3
            if (rx, rz) not in reg_set:
                if (rx + rz) & 1:
                    rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 21, 24, 32
                else:
                    rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 18, 21, 28
                continue

            if sparse_mode:
                entry = c_get((cx, cz, lx, lz))
                if entry is None:
                    if not has_chunk(cx, cz):
                        rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 26, 31, 42
                    elif f_rgb is not None:
                        fj = (fy_off + fx_map[ix]) * 3
                        rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = f_rgb[fj], f_rgb[fj + 1], f_rgb[fj + 2]
                    else:
                        rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 30, 37, 50
                    continue
                r, g, b, hy = entry
            else:
                tile = t_get((cx, cz))
                if tile is None:
                    if not has_chunk(cx, cz):
                        rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 26, 31, 42
                    elif f_rgb is not None:
                        fj = (fy_off + fx_map[ix]) * 3
                        rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = f_rgb[fj], f_rgb[fj + 1], f_rgb[fj + 2]
                    else:
                        rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 30, 37, 50
                    continue
                trgb, th = tile
                ti = (lz << 4) | lx
                hy = th[ti]
                if hy == -32768:
                    rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 26, 31, 42
                    continue
                tj = ti * 3
                r, g, b = trgb[tj], trgb[tj + 1], trgb[tj + 2]

            if hy == -32768:
                rgb_buf[j], rgb_buf[j + 1], rgb_buf[j + 2] = 26, 31, 42
                continue

            h_grid[idx] = hy
            hl = h_grid[idx - 1] if ix > 0 else -32768
            hu = h_grid[idx - rw] if iy > 0 else -32768
            dh = ((hy - hl) if hl != -32768 else 0) + ((hy - hu) if hu != -32768 else 0)
            shade = 1.0 + dh * 0.055 * atten + (hy - 64) * 0.0008
            if shade < 0.68:
                shade = 0.68
            elif shade > 1.30:
                shade = 1.30
            rr = int(r * shade)
            gg = int(g * shade)
            bb = int(b * shade)
            rgb_buf[j] = 255 if rr > 255 else (0 if rr < 0 else rr)
            rgb_buf[j + 1] = 255 if gg > 255 else (0 if gg < 0 else gg)
            rgb_buf[j + 2] = 255 if bb > 255 else (0 if bb < 0 else bb)

    hdr = ('P6\n%d %d\n255\n' % (rw, rh)).encode('ascii')
    return hdr + bytes(rgb_buf), h_grid


def count_uncached_topdown(world, view_cx, view_cz, bpp, cw, ch, pixel_step, tile_cache, col_cache):
    """Zaehlt fehlende Chunks/Saeulen fuer das gegebene Vorschau-Raster."""
    rw = max(1, (cw + pixel_step - 1) // pixel_step)
    rh = max(1, (ch + pixel_step - 1) // pixel_step)
    wx_arr = [int(math.floor(view_cx + (ix * pixel_step + pixel_step * 0.5 - cw * 0.5) * bpp)) for ix in range(rw)]
    wz_arr = [int(math.floor(view_cz + (iy * pixel_step + pixel_step * 0.5 - ch * 0.5) * bpp)) for iy in range(rh)]
    x_cols = [(wx >> 4, wx & 15, wx >> 9) for wx in wx_arr]
    z_rows = [(wz >> 4, wz & 15, wz >> 9) for wz in wz_arr]
    reg_set = world.region_set()
    sparse_mode = (bpp * pixel_step >= _SPARSE_THRESHOLD)
    seen = set()
    missing = 0
    for cz, lz, rz in z_rows:
        for cx, lx, rx in x_cols:
            if (rx, rz) not in reg_set:
                continue
            key = (cx, cz, lx, lz) if sparse_mode else (cx, cz)
            if key in seen:
                continue
            seen.add(key)
            if sparse_mode:
                if key in col_cache:
                    continue
            elif key in tile_cache:
                continue
            if world.has_chunk(cx, cz):
                missing += 1
    return missing


def count_uncached_chunks(world, view_cx, view_cz, bpp, cw, ch, pixel_step, tile_cache, col_cache):
    """Zaehlt eindeutige fehlende existierende Chunks fuer das gegebene Vorschau-Raster."""
    rw = max(1, (cw + pixel_step - 1) // pixel_step)
    rh = max(1, (ch + pixel_step - 1) // pixel_step)
    wx_arr = [int(math.floor(view_cx + (ix * pixel_step + pixel_step * 0.5 - cw * 0.5) * bpp)) for ix in range(rw)]
    wz_arr = [int(math.floor(view_cz + (iy * pixel_step + pixel_step * 0.5 - ch * 0.5) * bpp)) for iy in range(rh)]
    x_cols = [(wx >> 4, wx & 15, wx >> 9) for wx in wx_arr]
    z_rows = [(wz >> 4, wz & 15, wz >> 9) for wz in wz_arr]
    reg_set = world.region_set()
    sparse_mode = (bpp * pixel_step >= _SPARSE_THRESHOLD)
    chunks = set()
    for cz, lz, rz in z_rows:
        for cx, lx, rx in x_cols:
            if (rx, rz) not in reg_set:
                continue
            if sparse_mode:
                if (cx, cz, lx, lz) in col_cache:
                    continue
            elif (cx, cz) in tile_cache:
                continue
            if (cx, cz) not in chunks and world.has_chunk(cx, cz):
                chunks.add((cx, cz))
    return len(chunks)


def render_topdown_ppm(world, view_cx, view_cz, bpp, cw, ch, pixel_step=2,
                       tile_cache=None, col_cache=None, water=True, extra=None,
                       ymin=None, ymax=None, cancel_fn=None, progress_fn=None, fallback=None):
    """Rendert eine Top-Down-Ansicht der Welt als PPM-Bytes + Hoehengitter."""
    if tile_cache is None:
        tile_cache = {}
    if col_cache is None:
        col_cache = {}

    rw = max(1, (cw + pixel_step - 1) // pixel_step)
    rh = max(1, (ch + pixel_step - 1) // pixel_step)
    wx_arr = [int(math.floor(view_cx + (ix * pixel_step + pixel_step * 0.5 - cw * 0.5) * bpp))
              for ix in range(rw)]
    wz_arr = [int(math.floor(view_cz + (iy * pixel_step + pixel_step * 0.5 - ch * 0.5) * bpp))
              for iy in range(rh)]
    x_cols = [(wx >> 4, wx & 15, wx >> 9) for wx in wx_arr]
    z_rows = [(wz >> 4, wz & 15, wz >> 9) for wz in wz_arr]

    reg_set = world.region_set()
    sparse_mode = (bpp * pixel_step >= _SPARSE_THRESHOLD)

    # Fehlende Chunks nach Region (von der Ansicht-Mitte nach aussen) und Sektor-Offset sortieren
    by_reg = defaultdict(list)
    by_chunk = {}
    viewport_keys = set()
    for cz, lz, rz in z_rows:
        for cx, lx, rx in x_cols:
            if (rx, rz) not in reg_set:
                continue
            if sparse_mode:
                key = (cx, cz, lx, lz)
                if key in viewport_keys:
                    continue
                viewport_keys.add(key)
                if key in col_cache:
                    continue
                ck = (cx, cz)
                lst = by_chunk.get(ck)
                if lst is None:
                    off, _ = world.chunk_loc(cx, cz)
                    if not off:
                        by_chunk[ck] = False
                        continue
                    lst = []
                    by_chunk[ck] = lst
                    by_reg[(rx, rz)].append((off, cx, cz, lst))
                if lst is not False:
                    lst.append((lx, lz))
            else:
                key = (cx, cz)
                if key in viewport_keys:
                    continue
                viewport_keys.add(key)
                if key in tile_cache:
                    continue
                off, _ = world.chunk_loc(cx, cz)
                if off:
                    by_reg[(rx, rz)].append((off, cx, cz))

    rcx = view_cx / 512.0 - 0.5
    rcz = view_cz / 512.0 - 0.5
    last_emit = time.monotonic()
    leg_cache = {}
    done_cnt = 0
    for rkey in sorted(by_reg, key=lambda rk: (rk[0] - rcx) ** 2 + (rk[1] - rcz) ** 2):
        items = by_reg[rkey]
        items.sort(key=lambda item: (item[0], item[1], item[2]))
        reg_data = world.read_region_bytes(rkey[0], rkey[1]) if len(items) >= 12 else None
        for item in items:
            if cancel_fn and (done_cnt & 7) == 0 and cancel_fn():
                return None
            if (done_cnt & 7) == 7:
                time.sleep(0)
            done_cnt += 1
            if sparse_mode:
                _, cx, cz, cols_list = item
                if (cx, cz) in tile_cache:
                    trgb, th = tile_cache[(cx, cz)]
                    for lx, lz in cols_list:
                        ti = (lz << 4) | lx
                        tj = ti * 3
                        col_cache[(cx, cz, lx, lz)] = (trgb[tj], trgb[tj + 1], trgb[tj + 2], th[ti])
                else:
                    try:
                        nbt = world.chunk_from_bytes(reg_data, cx, cz, minimal=True) if reg_data is not None else world.chunk(cx, cz)
                    except Exception:
                        nbt = None
                    if nbt:
                        cols_map = chunk_topdown_cols(nbt, cols_list, world.dim, water, extra, ymin, ymax, leg_cache)
                        for (lx, lz), val in cols_map.items():
                            col_cache[(cx, cz, lx, lz)] = val
                    else:
                        for lx, lz in cols_list:
                            col_cache[(cx, cz, lx, lz)] = (0, 0, 0, -32768)
            else:
                _, cx, cz = item
                try:
                    nbt = world.chunk_from_bytes(reg_data, cx, cz, minimal=True) if reg_data is not None else world.chunk(cx, cz)
                except Exception:
                    nbt = None
                if nbt:
                    tile_cache[(cx, cz)] = chunk_topdown_tile(nbt, world.dim, water, extra, ymin, ymax, leg_cache)
                else:
                    tile_cache[(cx, cz)] = (bytes(768), array('h', [-32768] * 256))

            if progress_fn and (done_cnt & 7) == 7:
                now = time.monotonic()
                if now - last_emit >= 0.18:
                    last_emit = now
                    ppm_p, hg_p = _assemble_topdown_ppm(
                        rw, rh, x_cols, z_rows, bpp, pixel_step, reg_set, world,
                        tile_cache, col_cache, sparse_mode, fallback=fallback)
                    progress_fn(ppm_p, pixel_step, hg_p, wx_arr, wz_arr)
        reg_data = None

    if cancel_fn and cancel_fn():
        return None

    ppm, h_grid = _assemble_topdown_ppm(
        rw, rh, x_cols, z_rows, bpp, pixel_step, reg_set, world,
        tile_cache, col_cache, sparse_mode, fallback=fallback)
    _trim_cache(tile_cache, 32000, keep=viewport_keys)
    _trim_cache(col_cache, 120000, keep=viewport_keys)
    return ppm, rw, rh, pixel_step, h_grid, wx_arr, wz_arr


# Richtungen: 0 +X, 1 -X, 2 +Y, 3 -Y, 4 +Z, 5 -Z
NORMALS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def greedy(mask):
    """mask: {(u, v): material} -> Liste (u, v, w, h, material)"""
    quads = []
    get = mask.get
    for (u, v) in sorted(mask, key=lambda k: (k[1], k[0])):
        m = get((u, v))
        if m is None:
            continue
        w = 1
        while get((u + w, v)) == m:
            w += 1
        h = 1
        while all(get((u + k, v + h)) == m for k in range(w)):
            h += 1
        for b in range(h):
            for a in range(w):
                del mask[(u + a, v + b)]
        quads.append((u, v, w, h, m))
    return quads


_DIR_VEC = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
_LEFT_DIR = {'east': 'north', 'north': 'west', 'west': 'south', 'south': 'east'}
_RIGHT_DIR = {'east': 'south', 'south': 'west', 'west': 'north', 'north': 'east'}
_BACK_QUAD = {'east': ((1, 0), (1, 1)), 'west': ((0, 0), (0, 1)),
              'south': ((0, 1), (1, 1)), 'north': ((0, 0), (1, 0))}
_LEFT_QUAD = {'east': ((0, 0), (1, 0)), 'west': ((0, 1), (1, 1)),
              'south': ((1, 0), (1, 1)), 'north': ((0, 0), (0, 1))}
_RIGHT_QUAD = {'east': ((0, 1), (1, 1)), 'west': ((0, 0), (1, 0)),
               'south': ((0, 0), (0, 1)), 'north': ((1, 0), (1, 1))}
_FACE_OCT = (0xAA, 0x55, 0xF0, 0x0F, 0xCC, 0x33)
_OPP_DIR = (1, 0, 3, 2, 5, 4)


def stair_octants(facing, half, shape):
    """Liefert die 8-Bit-Oktantenmaske fuer eine Treppe."""
    oy_b = 0 if half == 'bottom' else 1
    oy_s = 1 - oy_b
    mask = 0x0F if oy_b == 0 else 0xF0
    bq = set(_BACK_QUAD.get(facing, _BACK_QUAD['north']))
    lq = set(_LEFT_QUAD.get(facing, _LEFT_QUAD['north']))
    rq = set(_RIGHT_QUAD.get(facing, _RIGHT_QUAD['north']))
    if shape == 'outer_left':
        sq = bq & lq
    elif shape == 'outer_right':
        sq = bq & rq
    elif shape == 'inner_left':
        sq = bq | lq
    elif shape == 'inner_right':
        sq = bq | rq
    else:
        sq = bq
    for ox, oz in sq:
        mask |= 1 << ((oy_s << 2) | (oz << 1) | ox)
    return mask


def merge_2x2(m00, m10, m01, m11):
    """Fasst bis zu 4 Quadranten einer 2x2-Flaeche zu 0..2 Rechtecken (u0, v0, u1, v1) zusammen."""
    if m00 and m10 and m01 and m11:
        return ((0.0, 0.0, 1.0, 1.0),)
    out = []
    if m00 and m10:
        out.append((0.0, 0.0, 1.0, 0.5))
        m00 = m10 = False
    if m01 and m11:
        out.append((0.0, 0.5, 1.0, 1.0))
        m01 = m11 = False
    if m00 and m01:
        out.append((0.0, 0.0, 0.5, 1.0))
        m00 = m01 = False
    if m10 and m11:
        out.append((0.5, 0.0, 1.0, 1.0))
        m10 = m11 = False
    if m00:
        out.append((0.0, 0.0, 0.5, 0.5))
    if m10:
        out.append((0.5, 0.0, 1.0, 0.5))
    if m01:
        out.append((0.0, 0.5, 0.5, 1.0))
    if m11:
        out.append((0.5, 0.5, 1.0, 1.0))
    return out


def emit_quad(buf, d, pts, ox, oz, scale):
    """Schreibt ein Quad (4 Eckpunkte) mit korrekter Normale, UV und Wicklung."""
    nx, ny, nz = NORMALS[d]
    P, N, T, I = buf
    start = len(P) // 3
    for x, y, z in pts:
        P.extend(((x - ox) * scale, y * scale, (z - oz) * scale))
        N.extend((nx, ny, nz))
        if d == 0:
            T.extend((-z, -y))
        elif d == 1:
            T.extend((z, -y))
        elif d == 2:
            T.extend((x, z))
        elif d == 3:
            T.extend((x, -z))
        elif d == 4:
            T.extend((x, -y))
        else:
            T.extend((-x, -y))
    ax, ay, az = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2]
    bx, by, bz = pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2]
    cxp = (ay * bz - az * by) * nx + (az * bx - ax * bz) * ny + (ax * by - ay * bx) * nz
    if cxp > 0:
        I.extend((start, start + 1, start + 2, start, start + 2, start + 3))
    else:
        I.extend((start, start + 2, start + 1, start, start + 3, start + 2))


def emit_box(geo, x, y, z, bx0, by0, bz0, bx1, by1, bz1, kt, ks, kb, ox, oz, scale, cull_mask=0):
    """Schreibt bis zu 6 Seiten eines Quaders innerhalb eines Blocks; gibt Quad-Anzahl zurueck."""
    cnt = 0
    x0, x1 = x + bx0, x + bx1
    y0, y1 = y + by0, y + by1
    z0, z1 = z + bz0, z + bz1
    specs = (
        (0, ks, ((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0))),
        (1, ks, ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))),
        (2, kt, ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))),
        (3, kb, ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))),
        (4, ks, ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))),
        (5, ks, ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))),
    )
    for d, mat, pts in specs:
        if cull_mask & (1 << d):
            continue
        emit_quad(geo[mat], d, pts, ox, oz, scale)
        cnt += 1
    return cnt


def _emit_octant_block(geo, x, y, z, om, base_id, kt, ks, kb, grid, idx_cell,
                       SX, SY, SZ, strideY, is_full, oct_mask, state_base, trans, ox, oz, scale):
    """Schreibt Flaechen eines Oktanten-Blocks (Stufe/Treppe) mit Culling."""
    cnt = 0
    nbr_ids = (
        grid[idx_cell + 1] if x + 1 < SX else 0,
        grid[idx_cell - 1] if x > 0 else 0,
        grid[idx_cell + strideY] if y + 1 < SY else 0,
        grid[idx_cell - strideY] if y > 0 else 0,
        grid[idx_cell + SX] if z + 1 < SZ else 0,
        grid[idx_cell - SX] if z > 0 else 0,
    )
    for d in range(6):
        axis = d // 2
        pos = (d % 2 == 0)
        mat = kt if d == 2 else (kb if d == 3 else ks)

        def has_oct(mask_val, s, u, v):
            if axis == 0:
                bit = (v << 2) | (u << 1) | s
            elif axis == 1:
                bit = (s << 2) | (v << 1) | u
            else:
                bit = (v << 2) | (s << 1) | u
            return bool(mask_val & (1 << bit))

        def emit_uv_plane(p_coord, rects):
            nonlocal cnt
            buf = geo[mat]
            p_val = (x if axis == 0 else (y if axis == 1 else z)) + p_coord
            for u0, v0, u1, v1 in rects:
                if axis == 0:
                    pts = ((p_val, y + v0, z + u0), (p_val, y + v0, z + u1),
                           (p_val, y + v1, z + u1), (p_val, y + v1, z + u0))
                elif axis == 1:
                    pts = ((x + u0, p_val, z + v0), (x + u1, p_val, z + v0),
                           (x + u1, p_val, z + v1), (x + u0, p_val, z + v1))
                else:
                    pts = ((x + u0, y + v0, p_val), (x + u1, y + v0, p_val),
                           (x + u1, y + v1, p_val), (x + u0, y + v1, p_val))
                emit_quad(buf, d, pts, ox, oz, scale)
                cnt += 1

        # Innere Mittelebene (0.5)
        s_in = 0 if pos else 1
        s_out = 1 - s_in
        mid_rects = merge_2x2(
            has_oct(om, s_in, 0, 0) and not has_oct(om, s_out, 0, 0),
            has_oct(om, s_in, 1, 0) and not has_oct(om, s_out, 1, 0),
            has_oct(om, s_in, 0, 1) and not has_oct(om, s_out, 0, 1),
            has_oct(om, s_in, 1, 1) and not has_oct(om, s_out, 1, 1),
        )
        if mid_rects:
            emit_uv_plane(0.5, mid_rects)

        # Aeussere Blockgrenze (1.0 oder 0.0)
        if d == 3 and y == 0:
            continue
        ns = nbr_ids[d]
        if ns == 0:
            nom = 0
        elif is_full[ns]:
            nb = state_base[ns]
            nom = 0xFF if (not trans[nb] or nb == base_id) else 0
        elif oct_mask[ns]:
            nb = state_base[ns]
            nom = oct_mask[ns] if (not trans[nb] or nb == base_id) else 0
        else:
            nom = 0

        s_bnd = 1 if pos else 0
        s_nbr = 0 if pos else 1
        out_rects = merge_2x2(
            has_oct(om, s_bnd, 0, 0) and not has_oct(nom, s_nbr, 0, 0),
            has_oct(om, s_bnd, 1, 0) and not has_oct(nom, s_nbr, 1, 0),
            has_oct(om, s_bnd, 0, 1) and not has_oct(nom, s_nbr, 0, 1),
            has_oct(om, s_bnd, 1, 1) and not has_oct(nom, s_nbr, 1, 1),
        )
        if out_rects:
            emit_uv_plane(1.0 if pos else 0.0, out_rects)
    return cnt


def convert(world_path, out_path, x1, z1, x2, z2, ymin=None, ymax=None, dim='overworld',
            scale=1.0, water=True, jar=None, log=print, shape='rect', detailed_blocks=False, lang='de'):
    if shape not in ('rect', 'round'):
        raise ValueError('Unbekannte Form: %s' % shape)
    x1, x2 = min(x1, x2), max(x1, x2)
    z1, z2 = min(z1, z2), max(z1, z2)
    with World(world_path, dim) as world:
        return _convert_world(world, out_path, x1, z1, x2, z2, ymin, ymax,
                              scale, water, jar, log, shape, detailed_blocks, lang)


def _convert_world(world, out_path, x1, z1, x2, z2, ymin, ymax, scale, water, jar, log,
                   shape='rect', detailed_blocks=False, lang='de'):
    # Pruefen, ob fuer den Bereich ueberhaupt Region-Dateien existieren
    regs = world.regions()
    log(tr(lang, 'log_world', world.path))
    legacy_ids = legacy_registry(world.path)
    log(tr(lang, 'log_rdir', world.rdir, len(regs)))
    if not regs:
        raise RuntimeError(tr(lang, 'err_no_mca', world.rdir))
    need = {(rx, rz) for rx in range(x1 >> 9, (x2 >> 9) + 1) for rz in range(z1 >> 9, (z2 >> 9) + 1)}
    if not need & set(regs):
        raise RuntimeError(tr(lang, 'err_no_data_area', world.extent_hint()))

    if ymin is None or ymax is None:
        log(tr(lang, 'log_hm'))
        lo, hi = surface_range(world, x1, z1, x2, z2, shape=shape)
        if lo is None:
            lo, hi = 40, 200
            log(tr(lang, 'log_no_hm', lo, hi))
        if ymin is None:
            ymin = lo - 6
        if ymax is None:
            ymax = hi + 1
    ymin, ymax = min(ymin, ymax), max(ymin, ymax)
    SX, SY, SZ = x2 - x1 + 1, ymax - ymin + 1, z2 - z1 + 1
    shape_lbl = tr(lang, 'shape_round' if shape == 'round' else 'shape_rect')
    log(tr(lang, 'log_bounds', x1, x2, z1, z2, ymin, ymax, SX, SZ, SY, shape_lbl))

    is_round = (shape == 'round')
    wcx = (x1 + x2 + 1) * 0.5
    wcz = (z1 + z2 + 1) * 0.5
    mrx = max(0.5, SX * 0.5)
    mrz = max(0.5, SZ * 0.5)
    in_shape = None
    if is_round:
        in_shape = bytearray(SX * SZ)
        for gz in range(SZ):
            dz_n = ((gz + 0.5 - SZ * 0.5) / mrz) ** 2
            row_off = gz * SX
            for gx in range(SX):
                if ((gx + 0.5 - SX * 0.5) / mrx) ** 2 + dz_n <= 1.0:
                    in_shape[row_off + gx] = 1

    # ---- Bloecke & Zustaende laden --------------------------------------
    names = ['']            # globale Block-Material-IDs; 0 = leer
    base_ids = {}
    state_ids = {}          # (base_name, spec_or_None) -> state_id (0 = leer)
    state_base = [0]
    state_spec = [None]
    has_legacy_stairs = False

    def gid(entry):
        nonlocal has_legacy_stairs
        if isinstance(entry, tuple):
            full, spec = entry
        else:
            full, spec = entry, None
        n = short(full)
        skey = (n, spec)
        sid = state_ids.get(skey)
        if sid is not None:
            return sid
        if is_skipped(n) or (n == 'water' and not water) or n in ('bubble_column',):
            state_ids[skey] = 0
            return 0
        bid = base_ids.get(n)
        if bid is None:
            names.append(n)
            bid = len(names) - 1
            base_ids[n] = bid
        sid = len(state_base)
        state_base.append(bid)
        state_spec.append(spec)
        state_ids[skey] = sid
        if spec and spec[0] == 'stairs' and spec[3] is None:
            has_legacy_stairs = True
        return sid

    grid = array('H', bytes(2 * SX * SY * SZ))
    row_nonempty = bytearray(SY * SZ)
    cx_lo, cx_hi = x1 >> 4, x2 >> 4
    cz_lo, cz_hi = z1 >> 4, z2 >> 4
    by_reg_chunks = defaultdict(list)
    nchunks = 0
    for cx in range(cx_lo, cx_hi + 1):
        for cz in range(cz_lo, cz_hi + 1):
            if is_round:
                qx = min(max(wcx, cx * 16), cx * 16 + 16)
                qz = min(max(wcz, cz * 16), cz * 16 + 16)
                if ((qx - wcx) / mrx) ** 2 + ((qz - wcz) / mrz) ** 2 > 1.02:
                    continue
            by_reg_chunks[(cx >> 5, cz >> 5)].append((cx, cz))
            nchunks += 1

    done = 0
    found = 0
    sy_lo, sy_hi = ymin >> 4, ymax >> 4
    for (rx, rz), rchunks in sorted(by_reg_chunks.items()):
        reg_data = world.read_region_bytes(rx, rz)
        if not reg_data:
            done += len(rchunks)
            log(tr(lang, 'log_chunks', done, nchunks))
            continue
        rchunks.sort(key=lambda c: world.chunk_loc(c[0], c[1])[0])
        for cx, cz in rchunks:
            done += 1
            if (done & 3) == 0:
                time.sleep(0)
            if done % 16 == 0 or done == nchunks:
                log(tr(lang, 'log_chunks', done, nchunks))
            try:
                nbt = world.chunk_from_bytes(reg_data, cx, cz, minimal=True)
            except Exception as e:
                log('  Chunk %d,%d: %s' % (cx, cz, e))
                continue
            if not nbt:
                continue
            found += 1
            bx0, bz0 = cx * 16, cz * 16
            lx0, lx1 = max(x1, bx0) - bx0, min(x2, bx0 + 15) - bx0
            lz0, lz1 = max(z1, bz0) - bz0, min(z2, bz0 + 15) - bz0
            for sy, pal, idx in chunk_sections(nbt, legacy_ids, detailed=detailed_blocks, sy_lo=sy_lo, sy_hi=sy_hi):
                if sy < sy_lo or sy > sy_hi:
                    continue
                pmap = [gid(p) for p in pal]
                if not any(pmap):
                    continue
                by0 = sy * 16
                ly0, ly1 = max(ymin, by0) - by0, min(ymax, by0 + 15) - by0
                for ly in range(ly0, ly1 + 1):
                    gy = by0 + ly - ymin
                    gy_row_off = gy * SZ
                    for lz in range(lz0, lz1 + 1):
                        gz = bz0 + lz - z1
                        row_nonempty[gy_row_off + gz] = 1
                        row = (gy_row_off + gz) * SX + (bx0 - x1)
                        si = ly * 256 + lz * 16
                        if is_round:
                            srow = gz * SX + (bx0 - x1)
                            if idx is None:
                                v = pmap[0]
                                for lx in range(lx0, lx1 + 1):
                                    if in_shape[srow + lx]:
                                        grid[row + lx] = v
                            else:
                                for lx in range(lx0, lx1 + 1):
                                    if in_shape[srow + lx]:
                                        p = idx[si + lx]
                                        grid[row + lx] = pmap[p] if p < len(pmap) else 0
                        else:
                            if idx is None:
                                v = pmap[0]
                                for lx in range(lx0, lx1 + 1):
                                    grid[row + lx] = v
                            else:
                                for lx in range(lx0, lx1 + 1):
                                    p = idx[si + lx]
                                    grid[row + lx] = pmap[p] if p < len(pmap) else 0
        reg_data = None

    log(tr(lang, 'log_chunks_data', found, nchunks))
    log(tr(lang, 'log_btypes', len(names) - 1))
    if found == 0:
        raise RuntimeError(tr(lang, 'err_no_chunks', world.extent_hint()))
    if len(names) == 1:
        raise RuntimeError(tr(lang, 'err_no_blocks', ymin, ymax))

    # ---- 1.12 Treppen-Ecken ueber Nachbarn aufloesen ---------------------
    if detailed_blocks and has_legacy_stairs:
        updates = []
        for y in range(SY):
            time.sleep(0)
            yoff = y * SX * SZ
            for z in range(SZ):
                zoff = yoff + z * SX
                for x in range(SX):
                    i = zoff + x
                    sid = grid[i]
                    spec = state_spec[sid]
                    if not spec or spec[0] != 'stairs' or spec[3] is not None:
                        continue
                    _, f, half, _ = spec
                    dx, dz = _DIR_VEC.get(f, (0, -1))
                    inferred = 'straight'
                    # Vorne pruefen (Outer-Ecken)
                    fx, fz = x + dx, z + dz
                    if 0 <= fx < SX and 0 <= fz < SZ:
                        fspec = state_spec[grid[yoff + fz * SX + fx]]
                        if fspec and fspec[0] == 'stairs' and fspec[2] == half:
                            f2 = fspec[1]
                            if f2 == _LEFT_DIR[f]:
                                rx, rz = x + _DIR_VEC[_RIGHT_DIR[f]][0], z + _DIR_VEC[_RIGHT_DIR[f]][1]
                                rspec = state_spec[grid[yoff + rz * SX + rx]] if (0 <= rx < SX and 0 <= rz < SZ) else None
                                if not (rspec and rspec[0] == 'stairs' and rspec[1] == f and rspec[2] == half):
                                    inferred = 'outer_left'
                            elif f2 == _RIGHT_DIR[f]:
                                lx, lz = x + _DIR_VEC[_LEFT_DIR[f]][0], z + _DIR_VEC[_LEFT_DIR[f]][1]
                                lspec = state_spec[grid[yoff + lz * SX + lx]] if (0 <= lx < SX and 0 <= lz < SZ) else None
                                if not (lspec and lspec[0] == 'stairs' and lspec[1] == f and lspec[2] == half):
                                    inferred = 'outer_right'
                    # Hinten pruefen (Inner-Ecken)
                    if inferred == 'straight':
                        bx, bz = x - dx, z - dz
                        if 0 <= bx < SX and 0 <= bz < SZ:
                            bspec = state_spec[grid[yoff + bz * SX + bx]]
                            if bspec and bspec[0] == 'stairs' and bspec[2] == half:
                                f2 = bspec[1]
                                if f2 == _LEFT_DIR[f]:
                                    lx, lz = x + _DIR_VEC[_LEFT_DIR[f]][0], z + _DIR_VEC[_LEFT_DIR[f]][1]
                                    lspec = state_spec[grid[yoff + lz * SX + lx]] if (0 <= lx < SX and 0 <= lz < SZ) else None
                                    if not (lspec and lspec[0] == 'stairs' and lspec[1] == f and lspec[2] == half):
                                        inferred = 'inner_left'
                                elif f2 == _RIGHT_DIR[f]:
                                    rx, rz = x + _DIR_VEC[_RIGHT_DIR[f]][0], z + _DIR_VEC[_RIGHT_DIR[f]][1]
                                    rspec = state_spec[grid[yoff + rz * SX + rx]] if (0 <= rx < SX and 0 <= rz < SZ) else None
                                    if not (rspec and rspec[0] == 'stairs' and rspec[1] == f and rspec[2] == half):
                                        inferred = 'inner_right'
                    updates.append((i, gid((names[state_base[sid]], ('stairs', f, half, inferred)))))
        for i, new_sid in updates:
            grid[i] = new_sid

    # ---- Zustandstabellen fuer Culling & Sub-Bloecke --------------------
    trans = [False] + [is_transparent(n) for n in names[1:]]
    nstates = len(state_base)
    is_full = [False] * nstates
    oct_mask = [0] * nstates
    occ_mask = [0] * nstates
    state_kind = [''] * nstates
    for sid in range(1, nstates):
        b = state_base[sid]
        sp = state_spec[sid]
        if sp is None:
            is_full[sid] = True
            oct_mask[sid] = 0xFF
            if not trans[b]:
                occ_mask[sid] = 0x3F
        elif sp[0] == 'slab':
            om = 0xF0 if sp[1] == 'top' else 0x0F
            oct_mask[sid] = om
            state_kind[sid] = 'slab'
            if not trans[b]:
                occ_mask[sid] = sum((1 << d) for d in range(6) if (om & _FACE_OCT[d]) == _FACE_OCT[d])
        elif sp[0] == 'stairs':
            om = stair_octants(sp[1], sp[2], sp[3] or 'straight')
            oct_mask[sid] = om
            state_kind[sid] = 'stairs'
            if not trans[b]:
                occ_mask[sid] = sum((1 << d) for d in range(6) if (om & _FACE_OCT[d]) == _FACE_OCT[d])
        else:
            state_kind[sid] = sp[0]

    # ---- sichtbare Flaechen & Sub-Bloecke -------------------------------
    textured = jar is not None
    log(tr(lang, 'log_faces'))
    faces = [defaultdict(dict) for _ in range(6)]
    f0, f1, f2, f3, f4, f5 = faces
    geo = defaultdict(lambda: [array('f'), array('f'), array('f'), array('I')])
    ox, oz = SX / 2.0, SZ / 2.0
    nquads = 0
    strideY = SX * SZ
    is_opaque_full = [is_full[sid] and not trans[state_base[sid]] for sid in range(nstates)]
    mat_top = [state_base[sid] * 3 for sid in range(nstates)]
    mat_side = [state_base[sid] * 3 + (1 if textured else 0) for sid in range(nstates)]
    mat_bot = [state_base[sid] * 3 + (2 if textured else 0) for sid in range(nstates)]
    g = grid
    occ = occ_mask
    op_full = is_opaque_full
    m_top = mat_top
    m_side = mat_side
    m_bot = mat_bot
    row_ne = row_nonempty
    sx_m1, sy_m1, sz_m1 = SX - 1, SY - 1, SZ - 1

    for y in range(SY):
        f2y = f2[y]
        f3y = f3[y]
        inner_y = (0 < y < sy_m1)
        y_row = y * SZ
        y_base = y_row * SX
        for z in range(SZ):
            if not row_ne[y_row + z]:
                continue
            if (z & 15) == 0:
                time.sleep(0)
            f4z = f4[z]
            f5z = f5[z]
            inner_yz = inner_y and (0 < z < sz_m1)
            base = y_base + z * SX
            for x in range(SX):
                i = base + x
                sid = g[i]
                if not sid:
                    continue
                if op_full[sid]:
                    if inner_yz and 0 < x < sx_m1:
                        if ((occ[g[i + 1]] & 2) and (occ[g[i - 1]] & 1) and
                                (occ[g[i + strideY]] & 8) and (occ[g[i - strideY]] & 4) and
                                (occ[g[i + SX]] & 32) and (occ[g[i - SX]] & 16)):
                            continue
                    ms = m_side[sid]
                    n = g[i + 1] if x < sx_m1 else 0
                    if not (occ[n] & 2):
                        f0[x][(z, y)] = ms
                    n = g[i - 1] if x > 0 else 0
                    if not (occ[n] & 1):
                        f1[x][(z, y)] = ms
                    n = g[i + strideY] if y < sy_m1 else 0
                    if not (occ[n] & 8):
                        f2y[(x, z)] = m_top[sid]
                    if y > 0:
                        n = g[i - strideY]
                        if not (occ[n] & 4):
                            f3y[(x, z)] = m_bot[sid]
                    n = g[i + SX] if z < sz_m1 else 0
                    if not (occ[n] & 32):
                        f4z[(x, y)] = ms
                    n = g[i - SX] if z > 0 else 0
                    if not (occ[n] & 16):
                        f5z[(x, y)] = ms
                    continue

                b = state_base[sid]
                kt, ks, kb = m_top[sid], m_side[sid], m_bot[sid]

                if is_full[sid]:
                    tb = trans[b]
                    # +X / -X
                    n = g[i + 1] if x < sx_m1 else 0
                    if not (occ[n] & 2) and not (tb and state_base[n] == b and is_full[n]):
                        f0[x][(z, y)] = ks
                    n = g[i - 1] if x > 0 else 0
                    if not (occ[n] & 1) and not (tb and state_base[n] == b and is_full[n]):
                        f1[x][(z, y)] = ks
                    # +Y / -Y   (unterhalb des Bereichs: keine Bodenflaechen)
                    n = g[i + strideY] if y < sy_m1 else 0
                    if not (occ[n] & 8) and not (tb and state_base[n] == b and is_full[n]):
                        f2y[(x, z)] = kt
                    if y > 0:
                        n = g[i - strideY]
                        if not (occ[n] & 4) and not (tb and state_base[n] == b and is_full[n]):
                            f3y[(x, z)] = kb
                    # +Z / -Z
                    n = g[i + SX] if z < sz_m1 else 0
                    if not (occ[n] & 32) and not (tb and state_base[n] == b and is_full[n]):
                        f4z[(x, y)] = ks
                    n = g[i - SX] if z > 0 else 0
                    if not (occ[n] & 16) and not (tb and state_base[n] == b and is_full[n]):
                        f5z[(x, y)] = ks
                elif oct_mask[sid]:
                    nquads += _emit_octant_block(
                        geo, x, y, z, oct_mask[sid], b, kt, ks, kb, grid, i,
                        SX, SY, SZ, strideY, is_full, oct_mask, state_base, trans, ox, oz, scale)
                else:
                    kind = state_kind[sid]
                    if kind in ('fence', 'wall'):
                        nu = grid[i + strideY] if y + 1 < SY else 0
                        nd = grid[i - strideY] if y > 0 else 0
                        cull_p = 0
                        if (occ_mask[nu] & 8) or state_kind[nu] == kind:
                            cull_p |= 4
                        if y == 0 or (occ_mask[nd] & 4) or state_kind[nd] == kind:
                            cull_p |= 8
                        if kind == 'fence':
                            nquads += emit_box(geo, x, y, z, 0.375, 0.0, 0.375, 0.625, 1.0, 0.625,
                                               kt, ks, kb, ox, oz, scale, cull_p)
                        else:
                            nquads += emit_box(geo, x, y, z, 0.25, 0.0, 0.25, 0.75, 1.0, 0.75,
                                               kt, ks, kb, ox, oz, scale, cull_p)

                        h_nbrs = (
                            (0, 1, grid[i + 1] if x + 1 < SX else 0),
                            (1, 0, grid[i - 1] if x > 0 else 0),
                            (4, 5, grid[i + SX] if z + 1 < SZ else 0),
                            (5, 4, grid[i - SX] if z > 0 else 0),
                        )
                        for d_out, d_opp, ns in h_nbrs:
                            if not ns:
                                continue
                            nk = state_kind[ns]
                            if not (nk in (kind, 'gate') or (occ_mask[ns] & (1 << d_opp))):
                                continue
                            ec = (1 << d_out) if (nk == kind or (occ_mask[ns] & (1 << d_opp))) else 0
                            if kind == 'fence':
                                for ry0, ry1 in ((0.375, 0.5625), (0.75, 0.9375)):
                                    if d_out == 0:
                                        bx0, bz0, bx1, bz1 = 0.625, 0.4375, 1.0, 0.5625
                                    elif d_out == 1:
                                        bx0, bz0, bx1, bz1 = 0.0, 0.4375, 0.375, 0.5625
                                    elif d_out == 4:
                                        bx0, bz0, bx1, bz1 = 0.4375, 0.625, 0.5625, 1.0
                                    else:
                                        bx0, bz0, bx1, bz1 = 0.4375, 0.0, 0.5625, 0.375
                                    nquads += emit_box(geo, x, y, z, bx0, ry0, bz0, bx1, ry1, bz1,
                                                       kt, ks, kb, ox, oz, scale, ec | (1 << d_opp))
                            else:
                                if d_out == 0:
                                    bx0, bz0, bx1, bz1 = 0.75, 0.3125, 1.0, 0.6875
                                elif d_out == 1:
                                    bx0, bz0, bx1, bz1 = 0.0, 0.3125, 0.25, 0.6875
                                elif d_out == 4:
                                    bx0, bz0, bx1, bz1 = 0.3125, 0.75, 0.6875, 1.0
                                else:
                                    bx0, bz0, bx1, bz1 = 0.3125, 0.0, 0.6875, 0.25
                                nquads += emit_box(geo, x, y, z, bx0, 0.0, bz0, bx1, 0.875, bz1,
                                                   kt, ks, kb, ox, oz, scale,
                                                   ec | (1 << d_opp) | (8 if y == 0 else 0))
                    elif kind == 'gate':
                        gf = state_spec[sid][1]
                        if gf in ('north', 'south'):
                            nquads += emit_box(geo, x, y, z, 0.0, 0.3125, 0.4375, 1.0, 0.9375, 0.5625,
                                               kt, ks, kb, ox, oz, scale)
                        else:
                            nquads += emit_box(geo, x, y, z, 0.4375, 0.3125, 0.0, 0.5625, 0.9375, 1.0,
                                               kt, ks, kb, ox, oz, scale)
        if y % 16 == 0:
            log(tr(lang, 'log_layer', y + 1, SY))
    del grid

    # ---- Greedy-Meshing & Geometrie -------------------------------------
    log(tr(lang, 'log_greedy'))
    slice_n = 0
    for d in range(6):
        axis, pos = d // 2, (d % 2 == 0)
        for s, mask in faces[d].items():
            slice_n += 1
            if (slice_n & 7) == 0:
                time.sleep(0)
            p = s + 1 if pos else s
            for (u, v, w, h, m) in greedy(mask):
                nquads += 1
                cs = ((u, v), (u + w, v), (u + w, v + h), (u, v + h))
                if axis == 0:
                    pts = [(p, cv, cu) for cu, cv in cs]
                elif axis == 1:
                    pts = [(cu, p, cv) for cu, cv in cs]
                else:
                    pts = [(cu, cv, p) for cu, cv in cs]
                emit_quad(geo[m], d, pts, ox, oz, scale)
    log(tr(lang, 'log_quads', nquads, nquads * 2))

    # ---- Materialien ----------------------------------------------------
    texsrc = None
    if textured:
        try:
            texsrc = TextureSource(jar)
            log(tr(lang, 'log_tex_from', jar))
        except Exception as e:
            log(tr(lang, 'log_tex_fail', e))
    materials, textures, images, img_index = [], [], [], {}
    prims = []
    for mi, m in enumerate(sorted(geo)):
        if (mi & 15) == 0:
            time.sleep(0)
        if not geo[m][0]:
            continue
        b, fk = divmod(m, 3)
        n = names[b]
        r, g, bl, a = block_color(n)
        mat = {'name': n + ('', '_side', '_bottom')[fk] if textured else n,
               'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 1.0},
               'doubleSided': False}
        tex = texsrc.lookup(n, fk) if texsrc else None
        if tex:
            tname, png, tint = tex
            if tname not in img_index:
                img_index[tname] = len(textures)
                images.append((tname, png))
                textures.append({'sampler': 0, 'source': len(images) - 1})
            mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': img_index[tname]}
            mat['pbrMetallicRoughness']['baseColorFactor'] = list(tint) + [1.0]
            if trans[b]:
                if 'stained_glass' in n or n in ('ice', 'slime_block', 'honey_block'):
                    mat['alphaMode'] = 'BLEND'
                else:
                    mat['alphaMode'] = 'MASK'
                    mat['alphaCutoff'] = 0.5
        else:
            mat['pbrMetallicRoughness']['baseColorFactor'] = [r, g, bl, a]
            if a < 1.0:
                mat['alphaMode'] = 'BLEND'
        materials.append(mat)
        prims.append((len(materials) - 1, geo[m]))
    if images:
        log(tr(lang, 'log_tex_emb', len(images)))

    write_glb(out_path, prims, materials, textures, images)
    size = os.path.getsize(out_path) / 1048576.0
    log(tr(lang, 'log_done', out_path, size, SX * scale, SZ * scale))
    log(tr(lang, 'log_zone_hint'))
    if size > 300:
        log(tr(lang, 'log_large_warn'))
    return out_path


# =============================================================================
# GLB-Export
# =============================================================================

def write_glb(path, prims, materials, textures, images):
    bin_ = bytearray()
    views, accessors = [], []

    def add_view(data, target=None):
        while len(bin_) % 4:
            bin_.append(0)
        v = {'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data)}
        if target:
            v['target'] = target
        bin_.extend(data)
        views.append(v)
        return len(views) - 1

    def le(arr):
        if sys.byteorder != 'little':
            arr = array(arr.typecode, arr)
            arr.byteswap()
        return arr.tobytes()

    def add_acc(arr, ctype, typ, comps, target, minmax=False):
        acc = {'bufferView': add_view(le(arr), target), 'componentType': ctype,
               'count': len(arr) // comps, 'type': typ}
        if minmax:
            acc['min'] = [min(arr[i::comps]) for i in range(comps)]
            acc['max'] = [max(arr[i::comps]) for i in range(comps)]
        accessors.append(acc)
        return len(accessors) - 1

    gl_prims = []
    for mat, (P, N, T, I) in prims:
        if not P or not I:
            continue
        gl_prims.append({
            'attributes': {
                'POSITION': add_acc(P, 5126, 'VEC3', 3, 34962, True),
                'NORMAL': add_acc(N, 5126, 'VEC3', 3, 34962),
                'TEXCOORD_0': add_acc(T, 5126, 'VEC2', 2, 34962),
            },
            'indices': add_acc(I, 5125, 'SCALAR', 1, 34963),
            'material': mat,
            'mode': 4,
        })
    if not gl_prims:
        raise RuntimeError('Keine sichtbare Geometrie zum Exportieren gefunden.')

    # Godot erlaubt max. 256 Surfaces pro Mesh -> auf mehrere Meshes/Nodes verteilen
    PER = 200
    meshes = [{'name': 'MinecraftMap_%d' % (k // PER), 'primitives': gl_prims[k:k + PER]}
              for k in range(0, len(gl_prims), PER)] or [{'name': 'MinecraftMap_0', 'primitives': []}]
    nodes = [{'name': 'MinecraftMap', 'children': list(range(1, len(meshes) + 1))}]
    nodes += [{'name': m['name'], 'mesh': i} for i, m in enumerate(meshes)]
    gltf = {
        'asset': {'version': '2.0', 'generator': 'mc2zone'},
        'scene': 0,
        'scenes': [{'name': 'MinecraftMap', 'nodes': [0]}],
        'nodes': nodes,
        'meshes': meshes,
        'materials': materials,
        'accessors': accessors,
        'bufferViews': views,
    }
    if images:
        gltf['images'] = [{'name': n, 'mimeType': 'image/png', 'bufferView': add_view(png)} for n, png in images]
        gltf['textures'] = textures
        gltf['samplers'] = [{'magFilter': 9728, 'minFilter': 9986, 'wrapS': 10497, 'wrapT': 10497}]
    while len(bin_) % 4:
        bin_.append(0)
    gltf['buffers'] = [{'byteLength': len(bin_)}]
    js = json.dumps(gltf, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    out_dir = os.path.dirname(os.path.abspath(path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack('<II', len(bin_), 0x004E4942))
        f.write(bin_)


# =============================================================================
# GUI
# =============================================================================

def run_gui(_test_close_ms=None):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, simpledialog
    import queue

    # ---- Dunkles Studio-Theme -------------------------------------------
    BG = '#161922'
    CARD = '#1f2430'
    BORDER = '#2d3446'
    FIELD = '#11141c'
    FG = '#e6eaf2'
    MUTED = '#949eb0'
    ACCENT = '#22c55e'
    ACCENT_H = '#16a34a'
    BTN = '#2a3142'
    BTN_H = '#363f54'
    INFO_BG = '#172636'
    INFO_ACC = '#38bdf8'

    root = tk.Tk()
    root.geometry('1180x810')
    root.minsize(960, 700)
    root.configure(bg=BG)

    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except tk.TclError:
        pass

    style.configure('.', background=BG, foreground=FG, font=('Segoe UI', 9))
    style.configure('TFrame', background=BG)
    style.configure('Card.TFrame', background=CARD)
    style.configure('TLabel', background=BG, foreground=FG)
    style.configure('Card.TLabel', background=CARD, foreground=FG)
    style.configure('Muted.TLabel', background=BG, foreground=MUTED, font=('Segoe UI', 9))
    style.configure('CardMuted.TLabel', background=CARD, foreground=MUTED, font=('Segoe UI', 8))
    style.configure('Section.TLabel', background=CARD, foreground='#ffffff', font=('Segoe UI', 10, 'bold'))
    style.configure('TEntry', fieldbackground=FIELD, foreground=FG, insertcolor=FG,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=4)
    style.map('TEntry', bordercolor=[('focus', INFO_ACC)])
    style.configure('TCombobox', fieldbackground=FIELD, background=BTN, foreground=FG,
                    arrowcolor=FG, bordercolor=BORDER, padding=4)
    style.map('TCombobox', fieldbackground=[('readonly', FIELD)],
              foreground=[('readonly', FG)], selectbackground=[('readonly', FIELD)],
              selectforeground=[('readonly', FG)])
    style.configure('TButton', background=BTN, foreground=FG, bordercolor=BORDER,
                    lightcolor=BTN, darkcolor=BTN, padding=(8, 4))
    style.map('TButton', background=[('active', BTN_H), ('pressed', BTN_H), ('disabled', '#1b202b')],
              foreground=[('disabled', '#5b6475')])
    style.configure('LangActive.TButton', background=INFO_ACC, foreground='#06131d', bordercolor=INFO_ACC,
                    lightcolor=INFO_ACC, darkcolor=INFO_ACC, font=('Segoe UI', 8, 'bold'), padding=(8, 3))
    style.map('LangActive.TButton', background=[('active', '#0ea5e9')])
    style.configure('Lang.TButton', background=BTN, foreground=MUTED, bordercolor=BORDER,
                    lightcolor=BTN, darkcolor=BTN, font=('Segoe UI', 8), padding=(8, 3))
    style.map('Lang.TButton', background=[('active', BTN_H)], foreground=[('active', FG)])
    style.configure('Accent.TButton', background=ACCENT, foreground='#06130b', bordercolor=ACCENT_H,
                    lightcolor=ACCENT, darkcolor=ACCENT_H, font=('Segoe UI', 10, 'bold'), padding=(12, 8))
    style.map('Accent.TButton', background=[('active', ACCENT_H), ('pressed', '#15803d'), ('disabled', '#1f3b2a')],
              foreground=[('disabled', '#64748b')])
    style.configure('Card.TCheckbutton', background=CARD, foreground=FG)
    style.map('Card.TCheckbutton', background=[('active', CARD)], foreground=[('active', '#ffffff')])
    style.configure('Card.TRadiobutton', background=CARD, foreground=FG)
    style.map('Card.TRadiobutton', background=[('active', CARD)], foreground=[('active', '#ffffff')])
    style.configure('Horizontal.TProgressbar', troughcolor=FIELD, background=ACCENT,
                    bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT)
    style.configure('Horizontal.TScale', background=CARD, troughcolor=FIELD, bordercolor=BORDER)

    root.option_add('*TCombobox*Listbox.background', FIELD)
    root.option_add('*TCombobox*Listbox.foreground', FG)
    root.option_add('*TCombobox*Listbox.selectBackground', '#264f78')
    root.option_add('*TCombobox*Listbox.selectForeground', '#ffffff')

    q = queue.Queue()
    saves = find_saves_dir()

    v = {k: tk.StringVar() for k in ('world', 'out', 'cx', 'cz', 'rx', 'rz', 'ymin', 'ymax', 'scale', 'jar', 'dim')}
    v['rx'].set('96')
    v['rz'].set('96')
    v['scale'].set('1.0')
    v['ymin'].set('auto')
    v['ymax'].set('auto')
    v['cx'].set('0')
    v['cz'].set('0')
    v['dim'].set('overworld')
    v['jar'].set(find_minecraft_jar())
    water = tk.BooleanVar(value=True)
    use_tex = tk.BooleanVar(value=bool(v['jar'].get()))
    detailed_blocks = tk.BooleanVar(value=True)
    shape_var = tk.StringVar(value='rect')
    lock_ratio = tk.BooleanVar(value=False)

    state = {
        'lang': detect_default_lang(),
        'view_cx': 0.0,
        'view_cz': 0.0,
        'bpp': 1.5,
        'gen': 0,
        'after_id': None,
        'overlay_after_id': None,
        'preview_deferred': False,
        'tile_cache': {},
        'col_cache': {},
        'world_meta_cache': {},
        'extra': {},
        'regions': [],
        'world_bounds': None,
        'player_pos': None,
        'photo': None,
        'img_meta': None,
        'canvas_size': (0, 0),
        'last_render_key': None,
        'auto_out': None,
        'in_sync': False,
        'exporting': False,
        'export_proc': None,
        'export_cancelled': False,
        'p_status_key': 'preview_wait',
        'p_status_arg': None,
    }
    drag = {'mode': None, 'x0': 0, 'y0': 0, 'wx0': 0.0, 'wz0': 0.0,
            'moved': False, 'off_x': 0.0, 'off_z': 0.0, 'pan_cx': 0.0, 'pan_cz': 0.0,
            'west0': -96, 'east0': 96, 'north0': -96, 'south0': 96}

    def t(key, *args):
        return tr(state['lang'], key, *args)

    # ---- Layout: Header + Zwei Spalten ----------------------------------
    root.columnconfigure(0, weight=0, minsize=470)
    root.columnconfigure(1, weight=1)
    root.rowconfigure(1, weight=1)

    hdr = ttk.Frame(root, padding=(14, 10, 14, 6))
    hdr.grid(row=0, column=0, columnspan=2, sticky='ew')
    ttk.Label(hdr, text='mc2zone', font=('Segoe UI', 15, 'bold'), foreground='#ffffff').pack(side='left')
    subtitle_lbl = ttk.Label(hdr, text='', style='Muted.TLabel')
    subtitle_lbl.pack(side='left', pady=(4, 0))

    lang_box = ttk.Frame(hdr)
    lang_box.pack(side='right')
    btn_de = ttk.Button(lang_box, text='DE', width=3)
    btn_de.pack(side='left', padx=(0, 3))
    btn_en = ttk.Button(lang_box, text='EN', width=3)
    btn_en.pack(side='left')

    left = ttk.Frame(root, padding=(14, 0, 8, 12), width=470)
    left.grid(row=1, column=0, sticky='nsew')
    left.columnconfigure(0, weight=1)

    right = ttk.Frame(root, padding=(4, 0, 14, 12))
    right.grid(row=1, column=1, sticky='nsew')
    right.columnconfigure(0, weight=1)
    right.rowconfigure(0, weight=1)

    def make_card(parent, row_idx, pady=(0, 7)):
        outer = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        outer.grid(row=row_idx, column=0, sticky='ew', pady=pady)
        outer.columnconfigure(0, weight=1)
        inner = ttk.Frame(outer, style='Card.TFrame', padding=(10, 7))
        inner.pack(fill='both', expand=True)
        inner.columnconfigure(1, weight=1)
        sec_lbl = ttk.Label(inner, text='', style='Section.TLabel')
        sec_lbl.grid(row=0, column=0, columnspan=3, sticky='w', pady=(0, 5))
        return inner, sec_lbl

    # ---- Card 1: Welt & Quelle ------------------------------------------
    c1, sec1_lbl = make_card(left, 0)
    lbl_world = ttk.Label(c1, text='', style='Card.TLabel')
    lbl_world.grid(row=1, column=0, sticky='w', pady=2, padx=(0, 8))
    ttk.Entry(c1, textvariable=v['world'], width=34).grid(row=1, column=1, sticky='ew', pady=2)
    world_btn = ttk.Button(c1, text='…', width=3)
    world_btn.grid(row=1, column=2, padx=(4, 0), pady=2)

    lbl_dim = ttk.Label(c1, text='', style='Card.TLabel')
    lbl_dim.grid(row=2, column=0, sticky='w', pady=2, padx=(0, 8))
    dim_row = ttk.Frame(c1, style='Card.TFrame')
    dim_row.grid(row=2, column=1, columnspan=2, sticky='ew', pady=2)
    dim_cb = ttk.Combobox(dim_row, textvariable=v['dim'], values=list(DIMENSIONS), state='readonly', width=12)
    dim_cb.pack(side='left')
    world_badge = ttk.Label(dim_row, text='', style='CardMuted.TLabel', width=18, anchor='e')
    world_badge.pack(side='right')

    # ---- Card 2: Bereich & Maßstab --------------------------------------
    c2, sec2_lbl = make_card(left, 1)
    lbl_shape = ttk.Label(c2, text='', style='Card.TLabel')
    lbl_shape.grid(row=1, column=0, sticky='w', pady=2, padx=(0, 8))
    shp_row = ttk.Frame(c2, style='Card.TFrame')
    shp_row.grid(row=1, column=1, columnspan=2, sticky='ew', pady=2)
    rb_rect = ttk.Radiobutton(shp_row, text='', variable=shape_var, value='rect', style='Card.TRadiobutton')
    rb_rect.pack(side='left', padx=(0, 10))
    rb_round = ttk.Radiobutton(shp_row, text='', variable=shape_var, value='round', style='Card.TRadiobutton')
    rb_round.pack(side='left', padx=(0, 10))
    chk_lock = ttk.Checkbutton(shp_row, text='', variable=lock_ratio, style='Card.TCheckbutton')
    chk_lock.pack(side='right')

    lbl_center = ttk.Label(c2, text='', style='Card.TLabel')
    lbl_center.grid(row=2, column=0, sticky='w', pady=2, padx=(0, 8))
    mid_row = ttk.Frame(c2, style='Card.TFrame')
    mid_row.grid(row=2, column=1, columnspan=2, sticky='ew', pady=2)
    ttk.Entry(mid_row, textvariable=v['cx'], width=7).pack(side='left')
    ttk.Label(mid_row, text=' / ', style='Card.TLabel').pack(side='left')
    ttk.Entry(mid_row, textvariable=v['cz'], width=7).pack(side='left')
    btn_player = ttk.Button(mid_row, text='')
    btn_player.pack(side='left', padx=(8, 4))
    btn_wmid = ttk.Button(mid_row, text='')
    btn_wmid.pack(side='left')

    lbl_rad = ttk.Label(c2, text='', style='Card.TLabel')
    lbl_rad.grid(row=3, column=0, sticky='w', pady=2, padx=(0, 8))
    rad_row = ttk.Frame(c2, style='Card.TFrame')
    rad_row.grid(row=3, column=1, columnspan=2, sticky='ew', pady=2)
    rad_row.columnconfigure(3, weight=1)
    ttk.Entry(rad_row, textvariable=v['rx'], width=5).grid(row=0, column=0, sticky='w')
    ttk.Label(rad_row, text=' × ', style='Card.TLabel').grid(row=0, column=1)
    ent_rz = ttk.Entry(rad_row, textvariable=v['rz'], width=5)
    ent_rz.grid(row=0, column=2, sticky='w')
    rad_scale = ttk.Scale(rad_row, from_=16, to=512, orient='horizontal')
    rad_scale.set(96)
    rad_scale.grid(row=0, column=3, sticky='ew', padx=(8, 0))

    size_lbl = ttk.Label(c2, text='', style='CardMuted.TLabel', width=46)
    size_lbl.grid(row=4, column=1, columnspan=2, sticky='w', pady=(0, 3))

    lbl_ym = ttk.Label(c2, text='', style='Card.TLabel')
    lbl_ym.grid(row=5, column=0, sticky='w', pady=2, padx=(0, 8))
    ym_row = ttk.Frame(c2, style='Card.TFrame')
    ym_row.grid(row=5, column=1, columnspan=2, sticky='ew', pady=2)
    ttk.Label(ym_row, text='min', style='CardMuted.TLabel').pack(side='left')
    ttk.Entry(ym_row, textvariable=v['ymin'], width=6).pack(side='left', padx=(3, 8))
    ttk.Label(ym_row, text='max', style='CardMuted.TLabel').pack(side='left')
    ttk.Entry(ym_row, textvariable=v['ymax'], width=6).pack(side='left', padx=(3, 10))
    lbl_scale = ttk.Label(ym_row, text='', style='CardMuted.TLabel')
    lbl_scale.pack(side='left')
    ttk.Entry(ym_row, textvariable=v['scale'], width=5).pack(side='left', padx=(3, 0))

    # ---- Card 3: Darstellung & Texturen ---------------------------------
    c3, sec3_lbl = make_card(left, 2)
    chk_row = ttk.Frame(c3, style='Card.TFrame')
    chk_row.grid(row=1, column=0, columnspan=3, sticky='w', pady=(0, 2))
    chk_water = ttk.Checkbutton(chk_row, text='', variable=water, style='Card.TCheckbutton')
    chk_water.pack(side='left', padx=(0, 14))
    chk_tex = ttk.Checkbutton(chk_row, text='', variable=use_tex, style='Card.TCheckbutton')
    chk_tex.pack(side='left')

    chk_det = ttk.Checkbutton(c3, text='', variable=detailed_blocks, style='Card.TCheckbutton')
    chk_det.grid(row=2, column=0, columnspan=3, sticky='w', pady=(0, 3))

    lbl_jar = ttk.Label(c3, text='', style='Card.TLabel')
    lbl_jar.grid(row=3, column=0, sticky='w', pady=2, padx=(0, 8))
    ttk.Entry(c3, textvariable=v['jar'], width=34).grid(row=3, column=1, sticky='ew', pady=2)
    jar_btn = ttk.Button(c3, text='…', width=3)
    jar_btn.grid(row=3, column=2, padx=(4, 0), pady=2)

    # ---- Card 4: Ausgabe & The Zone -------------------------------------
    c4, sec4_lbl = make_card(left, 3)
    lbl_out = ttk.Label(c4, text='', style='Card.TLabel')
    lbl_out.grid(row=1, column=0, sticky='w', pady=2, padx=(0, 8))
    out_btns = ttk.Frame(c4, style='Card.TFrame')
    out_btns.grid(row=1, column=1, columnspan=2, sticky='ew', pady=2)
    out_btns.columnconfigure(0, weight=1)
    ttk.Entry(out_btns, textvariable=v['out'], width=22).grid(row=0, column=0, sticky='ew')
    out_pick_btn = ttk.Button(out_btns, text='…', width=3)
    out_pick_btn.grid(row=0, column=1, padx=(4, 0))
    zone_pick_btn = ttk.Button(out_btns, text='')
    zone_pick_btn.grid(row=0, column=2, padx=(4, 0))

    info_wrap = tk.Frame(c4, bg=INFO_BG, highlightbackground='#264766', highlightthickness=1)
    info_wrap.grid(row=2, column=0, columnspan=3, sticky='ew', pady=(6, 0))
    tk.Frame(info_wrap, bg=INFO_ACC, width=3).pack(side='left', fill='y')
    zone_hint_lbl = tk.Label(
        info_wrap, text='', bg=INFO_BG, fg='#cfe8ff',
        font=('Segoe UI', 8), justify='left', wraplength=400, padx=8, pady=5)
    zone_hint_lbl.pack(side='left', fill='x', expand=True)

    # ---- Export-Button, Fortschritt & Protokoll -------------------------
    act = ttk.Frame(left, padding=(0, 2, 0, 6))
    act.grid(row=4, column=0, sticky='ew')
    act.columnconfigure(0, weight=1)
    btn = ttk.Button(act, text='', style='Accent.TButton')
    btn.grid(row=0, column=0, sticky='ew', pady=(0, 6))
    pb = ttk.Progressbar(act, mode='indeterminate')
    pb.grid(row=1, column=0, sticky='ew')

    log_card = tk.Frame(left, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    log_card.grid(row=5, column=0, sticky='nsew')
    left.rowconfigure(5, weight=1)
    log_inner = ttk.Frame(log_card, style='Card.TFrame', padding=6)
    log_inner.pack(fill='both', expand=True)
    log_inner.columnconfigure(0, weight=1)
    log_inner.rowconfigure(0, weight=1)
    txt = tk.Text(log_inner, height=6, width=48, state='disabled', wrap='word',
                  bg='#10131a', fg='#cbd5e1', insertbackground=FG, relief='flat',
                  font=('Consolas', 9), padx=6, pady=4)
    txt.grid(row=0, column=0, sticky='nsew')
    sb = ttk.Scrollbar(log_inner, orient='vertical', command=txt.yview)
    sb.grid(row=0, column=1, sticky='ns')
    txt.configure(yscrollcommand=sb.set)

    # ---- Rechte Spalte: Top-Down Vorschau-Karte -------------------------
    p_card = tk.Frame(right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    p_card.grid(row=0, column=0, sticky='nsew')
    p_card.columnconfigure(0, weight=1)
    p_card.rowconfigure(1, weight=1)

    p_top = ttk.Frame(p_card, style='Card.TFrame', padding=(10, 8, 10, 6))
    p_top.grid(row=0, column=0, sticky='ew')
    p_title_lbl = ttk.Label(p_top, text='', style='Section.TLabel')
    p_title_lbl.pack(side='left')
    p_status = ttk.Label(p_top, text='', style='CardMuted.TLabel', width=22)
    p_status.pack(side='left', padx=(10, 0), pady=(2, 0))

    p_btns = ttk.Frame(p_top, style='Card.TFrame')
    p_btns.pack(side='right')
    btn_fit_sel = ttk.Button(p_btns, text='')
    btn_fit_sel.pack(side='left', padx=2)
    btn_fit_pl = ttk.Button(p_btns, text='')
    btn_fit_pl.pack(side='left', padx=2)
    btn_fit_all = ttk.Button(p_btns, text='')
    btn_fit_all.pack(side='left', padx=2)
    btn_zout = ttk.Button(p_btns, text='−', width=3)
    btn_zout.pack(side='left', padx=(6, 2))
    btn_zin = ttk.Button(p_btns, text='+', width=3)
    btn_zin.pack(side='left', padx=2)

    canvas = tk.Canvas(p_card, bg='#12151e', highlightthickness=0, cursor='crosshair')
    canvas.grid(row=1, column=0, sticky='nsew', padx=8)

    p_foot = ttk.Frame(p_card, style='Card.TFrame', padding=(10, 5, 10, 7))
    p_foot.grid(row=2, column=0, sticky='ew')
    p_help_lbl = ttk.Label(p_foot, text='', style='CardMuted.TLabel')
    p_help_lbl.pack(side='left')
    cursor_lbl = ttk.Label(p_foot, text='X —   Z —   Y —', style='CardMuted.TLabel', width=24, anchor='e')
    cursor_lbl.pack(side='right')

    # ---- Hilfsfunktionen GUI --------------------------------------------
    def loglines(lines):
        if not lines:
            return
        txt.configure(state='normal')
        txt.insert('end', '\n'.join(lines) + '\n')
        txt.see('end')
        txt.configure(state='disabled')

    def logline(s):
        loglines([s])

    def parse_int(var, default=0):
        try:
            return int(var.get().strip())
        except ValueError:
            return default

    def set_p_status(key, arg=None):
        state['p_status_key'] = key
        state['p_status_arg'] = arg
        p_status.configure(text=t(key, arg) if arg is not None else t(key))

    def update_size_label():
        rx = max(1, parse_int(v['rx'], 96))
        rz = max(1, parse_int(v['rz'], 96))
        try:
            sc = float(v['scale'].get().replace(',', '.'))
        except ValueError:
            sc = 1.0
        cx_ch = (2 * rx + 15) // 16
        cz_ch = (2 * rz + 15) // 16
        sh_txt = t('shape_round' if shape_var.get() == 'round' else 'shape_rect')
        size_lbl.configure(text=t('size_info', 2 * rx * sc, 2 * rz * sc, 2 * rx, 2 * rz, sh_txt, cx_ch * cz_ch))

    def set_center(cx, cz):
        state['in_sync'] = True
        v['cx'].set(str(int(cx)))
        v['cz'].set(str(int(cz)))
        state['in_sync'] = False
        redraw_overlay()

    def set_radii(rx, rz):
        rx = max(4, int(rx))
        rz = rx if lock_ratio.get() else max(4, int(rz))
        state['in_sync'] = True
        v['rx'].set(str(rx))
        v['rz'].set(str(rz))
        rad_scale.set(min(512, max(16, max(rx, rz))))
        state['in_sync'] = False
        update_size_label()
        redraw_overlay()

    def w2s(wx, wz):
        cw, ch = state['canvas_size']
        if cw < 2 or ch < 2:
            cw = max(1, canvas.winfo_width())
            ch = max(1, canvas.winfo_height())
        return cw * 0.5 + (wx - state['view_cx']) / state['bpp'], ch * 0.5 + (wz - state['view_cz']) / state['bpp']

    def s2w(sx, sy):
        cw, ch = state['canvas_size']
        if cw < 2 or ch < 2:
            cw = max(1, canvas.winfo_width())
            ch = max(1, canvas.winfo_height())
        return state['view_cx'] + (sx - cw * 0.5) * state['bpp'], state['view_cz'] + (sy - ch * 0.5) * state['bpp']

    def reposition_map_item():
        meta = state['img_meta']
        if meta is not None and abs(meta[2] - state['bpp']) < 1e-6:
            ix0, iy0 = w2s(meta[0], meta[1])
            canvas.coords('map', ix0, iy0)

    def schedule_overlay(delay=25):
        if state['overlay_after_id'] is not None:
            root.after_cancel(state['overlay_after_id'])
        state['overlay_after_id'] = root.after(delay, redraw_overlay)

    def nice_grid_step(bpp):
        target = bpp * 110.0
        for step in (16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384):
            if step >= target:
                return step
        return 16384

    def redraw_overlay():
        if state['overlay_after_id'] is not None:
            root.after_cancel(state['overlay_after_id'])
            state['overlay_after_id'] = None
        canvas.delete('overlay')
        cw, ch = state['canvas_size']
        if cw < 2 or ch < 2:
            cw = canvas.winfo_width()
            ch = canvas.winfo_height()
        if cw < 20 or ch < 20:
            return
        bpp = state['bpp']
        reposition_map_item()

        w_left, w_top = s2w(0, 0)
        w_right, w_bot = s2w(cw, ch)

        regs = state['regions']
        if regs and (512.0 / bpp) < 12.0:
            rx0, rx1 = int(math.floor(w_left / 512.0)) - 1, int(math.floor(w_right / 512.0)) + 1
            rz0, rz1 = int(math.floor(w_top / 512.0)) - 1, int(math.floor(w_bot / 512.0)) + 1
            for rrx, rrz in regs:
                if rx0 <= rrx <= rx1 and rz0 <= rrz <= rz1:
                    ax, ay = w2s(rrx * 512, rrz * 512)
                    bx, by = w2s((rrx + 1) * 512, (rrz + 1) * 512)
                    if bx - ax < 4:
                        cxm, cym = (ax + bx) * 0.5, (ay + by) * 0.5
                        ax, bx = cxm - 2, cxm + 2
                        ay, by = cym - 2, cym + 2
                    canvas.create_rectangle(ax, ay, bx, by, fill='#1e3d2b', outline='#2d6a47', tags='overlay')

        gstep = nice_grid_step(bpp)
        gx = int(math.floor(w_left / gstep)) * gstep
        while gx <= w_right:
            sx, _ = w2s(gx, 0)
            col = '#323a4d' if gx == 0 else '#242a38'
            canvas.create_line(sx, 0, sx, ch, fill=col, width=1, tags='overlay')
            if 22 < sx < cw - 20:
                canvas.create_text(sx + 4, 8, text=str(gx), anchor='nw', fill='#6c768a',
                                   font=('Segoe UI', 8), tags='overlay')
            gx += gstep
        gz = int(math.floor(w_top / gstep)) * gstep
        while gz <= w_bot:
            _, sy = w2s(0, gz)
            col = '#323a4d' if gz == 0 else '#242a38'
            canvas.create_line(0, sy, cw, sy, fill=col, width=1, tags='overlay')
            if 18 < sy < ch - 18:
                canvas.create_text(6, sy + 3, text=str(gz), anchor='nw', fill='#6c768a',
                                   font=('Segoe UI', 8), tags='overlay')
            gz += gstep

        pos = state['player_pos']
        if pos:
            px, py = w2s(pos[0], pos[2])
            if -20 <= px <= cw + 20 and -20 <= py <= ch + 20:
                d = 6
                canvas.create_polygon(px, py - d, px + d, py, px, py + d, px - d, py,
                                      fill=INFO_ACC, outline='#081622', width=2, tags='overlay')
                canvas.create_text(px + 10, py, text=t('player_tag'), anchor='w',
                                   fill=INFO_ACC, font=('Segoe UI', 8, 'bold'), tags='overlay')

        # Auswahl-Form (Rechteck oder Ellipse/Kreis)
        cx, cz = parse_int(v['cx'], 0), parse_int(v['cz'], 0)
        rx = max(1, parse_int(v['rx'], 96))
        rz = max(1, parse_int(v['rz'], 96))
        x0, y0 = w2s(cx - rx, cz - rz)
        x1, y1 = w2s(cx + rx, cz + rz)
        mx, my = w2s(cx, cz)

        if shape_var.get() == 'round':
            canvas.create_rectangle(x0, y0, x1, y1, outline='#2b583d', dash=(3, 4), width=1, tags='overlay')
            canvas.create_oval(x0, y0, x1, y1, outline='#090d12', width=4, tags='overlay')
            canvas.create_oval(x0, y0, x1, y1, outline=ACCENT, width=2, tags='overlay')
        else:
            canvas.create_rectangle(x0, y0, x1, y1, outline='#090d12', width=4, tags='overlay')
            canvas.create_rectangle(x0, y0, x1, y1, outline=ACCENT, width=2, tags='overlay')

        if max(x1 - x0, y1 - y0) > 24:
            for hx, hy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1),
                           (mx, y0), (mx, y1), (x0, my), (x1, my)):
                canvas.create_rectangle(hx - 4, hy - 4, hx + 4, hy + 4,
                                        fill=ACCENT, outline='#090d12', width=1, tags='overlay')
        canvas.create_line(mx - 8, my, mx + 8, my, fill='#090d12', width=3, tags='overlay')
        canvas.create_line(mx, my - 8, mx, my + 8, fill='#090d12', width=3, tags='overlay')
        canvas.create_line(mx - 7, my, mx + 7, my, fill=ACCENT, width=2, tags='overlay')
        canvas.create_line(mx, my - 7, mx, my + 7, fill=ACCENT, width=2, tags='overlay')

        sh_lbl = t('shape_round' if shape_var.get() == 'round' else 'shape_rect')
        lbl = t('sel_pill', cx, cz, 2 * rx, 2 * rz, sh_lbl)
        tx = max(10, min(cw - 10, mx))
        ty = y0 - 14 if y0 > 26 else min(ch - 14, y1 + 14)
        tid = canvas.create_text(tx, ty, text=lbl, fill='#ffffff', font=('Segoe UI', 8, 'bold'), tags='overlay')
        bb = canvas.bbox(tid)
        if bb:
            bg_id = canvas.create_rectangle(bb[0] - 6, bb[1] - 2, bb[2] + 6, bb[3] + 2,
                                            fill='#0d131d', outline=ACCENT, width=1, tags='overlay')
            canvas.tag_lower(bg_id, tid)

        bar_blocks = gstep
        bar_px = bar_blocks / bpp
        while bar_px > 140 and bar_blocks > 1:
            bar_blocks //= 2
            bar_px = bar_blocks / bpp
        while bar_px < 45:
            bar_blocks *= 2
            bar_px = bar_blocks / bpp
        bx0, by0 = 14, ch - 14
        canvas.create_line(bx0, by0, bx0 + bar_px, by0, fill='#e6eaf2', width=2, tags='overlay')
        canvas.create_line(bx0, by0 - 4, bx0, by0 + 1, fill='#e6eaf2', width=2, tags='overlay')
        canvas.create_line(bx0 + bar_px, by0 - 4, bx0 + bar_px, by0 + 1, fill='#e6eaf2', width=2, tags='overlay')
        canvas.create_text(bx0 + bar_px + 6, by0, text=t('blocks_unit', bar_blocks),
                           anchor='w', fill='#cbd5e1', font=('Segoe UI', 8), tags='overlay')

        if not regs and not v['world'].get():
            canvas.create_text(cw * 0.5, ch * 0.5, text=t('preview_empty'),
                               fill=MUTED, font=('Segoe UI', 11), tags='overlay')

    # ---- Vorschau asynchron rendern -------------------------------------
    def schedule_preview(delay=75):
        if state['exporting']:
            state['preview_deferred'] = True
            return
        if state['after_id'] is not None:
            root.after_cancel(state['after_id'])
        state['after_id'] = root.after(delay, start_preview_render)

    def start_preview_render():
        state['after_id'] = None
        if state['exporting']:
            state['preview_deferred'] = True
            return
        wpath = v['world'].get().strip()
        if not wpath or not os.path.isdir(wpath):
            return
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw < 32 or ch < 32:
            schedule_preview(120)
            return

        view_cx = state['view_cx']
        view_cz = state['view_cz']
        bpp = state['bpp']
        dim = v['dim'].get()
        wat = water.get()
        ymin_s = v['ymin'].get().strip().lower()
        ymax_s = v['ymax'].get().strip().lower()
        try:
            ymin = None if ymin_s in ('', 'auto') else int(ymin_s)
            ymax = None if ymax_s in ('', 'auto') else int(ymax_s)
        except ValueError:
            ymin, ymax = None, None

        rkey = (wpath, dim, wat, ymin, ymax, round(view_cx, 2), round(view_cz, 2), round(bpp, 5), cw, ch)
        if rkey == state['last_render_key']:
            return
        state['last_render_key'] = rkey

        state['gen'] += 1
        gen = state['gen']
        set_p_status('preview_loading')
        tcache = state['tile_cache']
        ccache = state['col_cache']
        mcache = state['world_meta_cache']
        extra = state['extra']

        def worker():
            try:
                with World(wpath, dim, meta_cache=mcache) as w:
                    if len(w.regions()) == 0:
                        q.put(('__PREVIEW_STATUS__', gen, 'preview_no_regs', dim))
                        return
                    owx = view_cx - (cw * 0.5) * bpp
                    owz = view_cz - (ch * 0.5) * bpp

                    def make_prog():
                        def on_prog(ppm_p, st_p, hg_p, wxa_p, wza_p):
                            if gen == state['gen']:
                                q.put(('__PREVIEW__', gen, ppm_p, st_p, hg_p, wxa_p, wza_p, False,
                                       owx, owz, bpp, (cw + st_p - 1) // st_p, (ch + st_p - 1) // st_p))
                        return on_prog

                    step2 = 2 if bpp <= 1.5 else (3 if bpp <= 4.0 else 4)
                    for cand_s in (2, 3, 4, 6, 8, 12):
                        if cand_s < step2:
                            continue
                        step2 = cand_s
                        if count_uncached_chunks(w, view_cx, view_cz, bpp, cw, ch, step2, tcache, ccache) <= 2400:
                            break
                    missing = count_uncached_topdown(w, view_cx, view_cz, bpp, cw, ch, step2, tcache, ccache)
                    fb = None
                    if missing > 32:
                        step1 = 10 if bpp >= 1.0 else 6
                        for cand_s1 in (6, 8, 10, 12, 16, 24):
                            if cand_s1 < step1:
                                continue
                            step1 = cand_s1
                            if count_uncached_chunks(w, view_cx, view_cz, bpp, cw, ch, step1, tcache, ccache) <= 400:
                                break
                        if step1 > step2:
                            c1 = count_uncached_chunks(w, view_cx, view_cz, bpp, cw, ch, step1, tcache, ccache)
                            res1 = render_topdown_ppm(
                                w, view_cx, view_cz, bpp, cw, ch, pixel_step=step1,
                                tile_cache=tcache, col_cache=ccache, water=wat, extra=extra,
                                ymin=ymin, ymax=ymax, cancel_fn=lambda: gen != state['gen'],
                                progress_fn=make_prog() if c1 > 120 else None)
                            if res1 is None or gen != state['gen']:
                                return
                            ppm1, rw1, rh1, st1, hg1, wxa1, wza1 = res1
                            q.put(('__PREVIEW__', gen, ppm1, st1, hg1, wxa1, wza1, False, owx, owz, bpp, rw1, rh1))
                            nl1 = ppm1.find(b'\n', ppm1.find(b'\n', 3) + 1) + 1
                            fb = (rw1, rh1, st1, ppm1[nl1:])

                    res2 = render_topdown_ppm(
                        w, view_cx, view_cz, bpp, cw, ch, pixel_step=step2,
                        tile_cache=tcache, col_cache=ccache, water=wat, extra=extra,
                        ymin=ymin, ymax=ymax, cancel_fn=lambda: gen != state['gen'],
                        progress_fn=make_prog() if missing > 32 else None, fallback=fb)
                    if res2 is None or gen != state['gen']:
                        return
                    ppm2, rw2, rh2, st2, hg2, wxa2, wza2 = res2
                    q.put(('__PREVIEW__', gen, ppm2, st2, hg2, wxa2, wza2, True, owx, owz, bpp, rw2, rh2))
            except Exception as exc:
                q.put(('__PREVIEW_STATUS__', gen, 'preview_err', str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def invalidate_preview(reload_world=False):
        state['tile_cache'] = {}
        state['col_cache'] = {}
        state['img_meta'] = None
        state['last_render_key'] = None
        canvas.delete('map')
        state['photo'] = None
        if reload_world:
            state['world_meta_cache'] = {}
            load_world_meta()
        redraw_overlay()
        schedule_preview(30)

    def refresh_world_badge():
        if not v['world'].get().strip():
            world_badge.configure(text=t('no_world'))
        else:
            world_badge.configure(text=t('regions_n', len(state['regions'])))

    def load_world_meta():
        wpath = v['world'].get().strip()
        if not wpath or not os.path.isdir(wpath):
            state['regions'] = []
            state['world_bounds'] = None
            state['player_pos'] = None
            state['extra'] = {}
            refresh_world_badge()
            return
        state['player_pos'] = player_position(wpath)
        state['extra'] = legacy_registry(wpath)
        try:
            with World(wpath, v['dim'].get(), meta_cache=state['world_meta_cache']) as w:
                regs = w.regions()
                state['regions'] = regs
                if regs:
                    xs = [r[0] for r in regs]
                    zs = [r[1] for r in regs]
                    mx = sum(xs) / len(xs)
                    mz = sum(zs) / len(zs)
                    best = min(regs, key=lambda r: (r[0] - mx) ** 2 + (r[1] - mz) ** 2)
                    state['world_bounds'] = (min(xs) * 512, max(xs) * 512 + 511,
                                             min(zs) * 512, max(zs) * 512 + 511,
                                             best[0] * 512 + 256, best[1] * 512 + 256)
                else:
                    state['world_bounds'] = None
                refresh_world_badge()
        except Exception as exc:
            state['regions'] = []
            state['world_bounds'] = None
            world_badge.configure(text=str(exc)[:30])

    # ---- Ansicht zentrieren / zoomen ------------------------------------
    def fit_selection():
        cx, cz = parse_int(v['cx'], 0), parse_int(v['cz'], 0)
        rx = max(16, parse_int(v['rx'], 96))
        rz = max(16, parse_int(v['rz'], 96))
        cw = max(200, canvas.winfo_width())
        ch = max(200, canvas.winfo_height())
        state['view_cx'] = float(cx)
        state['view_cz'] = float(cz)
        state['bpp'] = max(0.25, min(256.0, max((rx * 2.5) / cw, (rz * 2.5) / ch)))
        redraw_overlay()
        schedule_preview(30)

    def fit_player():
        pos = state['player_pos'] or player_position(v['world'].get())
        if not pos:
            messagebox.showinfo(t('dlg_player_title'), t('msg_no_player'))
            return
        state['player_pos'] = pos
        state['view_cx'] = float(pos[0])
        state['view_cz'] = float(pos[2])
        rad = max(parse_int(v['rx'], 96), parse_int(v['rz'], 96))
        state['bpp'] = max(0.25, min(256.0, max(1.0, rad * 2.5 / max(200, min(canvas.winfo_width(), canvas.winfo_height())))))
        redraw_overlay()
        schedule_preview(30)

    def fit_world():
        wb = state['world_bounds']
        if not wb:
            return
        x0, x1, z0, z1, _, _ = wb
        cw = max(200, canvas.winfo_width())
        ch = max(200, canvas.winfo_height())
        state['view_cx'] = (x0 + x1) * 0.5
        state['view_cz'] = (z0 + z1) * 0.5
        state['bpp'] = max(0.25, min(256.0, max((x1 - x0) / (cw * 0.85), (z1 - z0) / (ch * 0.85))))
        redraw_overlay()
        schedule_preview(30)

    def zoom_at(factor, sx=None, sy=None):
        cw = max(1, canvas.winfo_width())
        ch = max(1, canvas.winfo_height())
        if sx is None:
            sx, sy = cw * 0.5, ch * 0.5
        wx, wz = s2w(sx, sy)
        new_bpp = max(0.08, min(256.0, state['bpp'] * factor))
        state['bpp'] = new_bpp
        state['view_cx'] = wx - (sx - cw * 0.5) * new_bpp
        state['view_cz'] = wz - (sy - ch * 0.5) * new_bpp
        redraw_overlay()
        schedule_preview(160)

    # ---- Maus-Interaktion auf dem Canvas (8 Griffe + Rechteck/Ellipse) --
    def hit_test(sx, sy):
        cx, cz = parse_int(v['cx'], 0), parse_int(v['cz'], 0)
        rx = max(1, parse_int(v['rx'], 96))
        rz = max(1, parse_int(v['rz'], 96))
        x0, y0 = w2s(cx - rx, cz - rz)
        x1, y1 = w2s(cx + rx, cz + rz)
        mx, my = w2s(cx, cz)
        handles = (('nw', x0, y0), ('ne', x1, y0), ('se', x1, y1), ('sw', x0, y1),
                   ('n', mx, y0), ('s', mx, y1), ('w', x0, my), ('e', x1, my))
        for name, hx, hy in handles:
            if abs(sx - hx) <= 8 and abs(sy - hy) <= 8:
                return name
        if abs(sx - mx) <= 10 and abs(sy - my) <= 10 and min(x1 - x0, y1 - y0) > 36:
            return 'move'
        if shape_var.get() == 'rect':
            if y0 - 8 <= sy <= y1 + 8:
                if abs(sx - x0) <= 8:
                    return 'w'
                if abs(sx - x1) <= 8:
                    return 'e'
            if x0 - 8 <= sx <= x1 + 8:
                if abs(sy - y0) <= 8:
                    return 'n'
                if abs(sy - y1) <= 8:
                    return 's'
        else:
            hrx = max(1.0, (x1 - x0) * 0.5)
            hry = max(1.0, (y1 - y0) * 0.5)
            dx, dy = (sx - mx) / hrx, (sy - my) / hry
            r_ell = math.hypot(dx, dy)
            if r_ell > 0.2 and abs(r_ell - 1.0) * min(hrx, hry) <= 8.0:
                ang = math.degrees(math.atan2(dy, dx))
                if -22.5 <= ang < 22.5:
                    return 'e'
                if 22.5 <= ang < 67.5:
                    return 'se'
                if 67.5 <= ang < 112.5:
                    return 's'
                if 112.5 <= ang < 157.5:
                    return 'sw'
                if ang >= 157.5 or ang < -157.5:
                    return 'w'
                if -157.5 <= ang < -112.5:
                    return 'nw'
                if -112.5 <= ang < -67.5:
                    return 'n'
                return 'ne'
        return 'new'

    def cursor_for_mode(mode):
        if mode == 'move':
            return 'fleur'
        if mode in ('e', 'w'):
            return 'sb_h_double_arrow'
        if mode in ('n', 's'):
            return 'sb_v_double_arrow'
        if mode in ('nw', 'ne', 'se', 'sw'):
            return 'sizing'
        return 'crosshair'

    def update_cursor_readout(sx, sy):
        wx, wz = s2w(sx, sy)
        iwx, iwz = int(math.floor(wx)), int(math.floor(wz))
        y_str = '—'
        meta = state['img_meta']
        if meta is not None:
            owx, owz, r_bpp, rw, rh, step, hg, _, _ = meta
            ix = int((sx - w2s(owx, owz)[0]) // step) if abs(r_bpp - state['bpp']) < 1e-6 else -1
            iy = int((sy - w2s(owx, owz)[1]) // step) if abs(r_bpp - state['bpp']) < 1e-6 else -1
            if 0 <= ix < rw and 0 <= iy < rh:
                hv = hg[iy * rw + ix]
                if hv != -32768:
                    y_str = str(hv)
        cursor_lbl.configure(text='X %d   Z %d   Y %s' % (iwx, iwz, y_str))

    def on_b1_press(e):
        wx, wz = s2w(e.x, e.y)
        mode = hit_test(e.x, e.y)
        cx, cz = parse_int(v['cx'], 0), parse_int(v['cz'], 0)
        rx, rz = max(1, parse_int(v['rx'], 96)), max(1, parse_int(v['rz'], 96))
        drag.update({
            'mode': mode, 'x0': e.x, 'y0': e.y, 'wx0': wx, 'wz0': wz,
            'moved': False, 'off_x': cx - wx, 'off_z': cz - wz,
            'west0': cx - rx, 'east0': cx + rx, 'north0': cz - rz, 'south0': cz + rz,
        })

    def on_b1_motion(e):
        m = drag['mode']
        if not m or m == 'pan':
            return
        wx, wz = s2w(e.x, e.y)
        if abs(e.x - drag['x0']) >= 4 or abs(e.y - drag['y0']) >= 4:
            drag['moved'] = True
        uniform = lock_ratio.get() or bool(e.state & 0x0001)

        if m == 'move':
            set_center(round(wx + drag['off_x']), round(wz + drag['off_z']))
        elif m == 'new':
            if drag['moved']:
                wx0, wz0 = drag['wx0'], drag['wz0']
                if uniform:
                    side = max(8.0, max(abs(wx - wx0), abs(wz - wz0)))
                    sx_d = 1.0 if wx >= wx0 else -1.0
                    sz_d = 1.0 if wz >= wz0 else -1.0
                    ax0, ax1 = min(wx0, wx0 + sx_d * side), max(wx0, wx0 + sx_d * side)
                    az0, az1 = min(wz0, wz0 + sz_d * side), max(wz0, wz0 + sz_d * side)
                else:
                    ax0, ax1 = min(wx0, wx), max(wx0, wx)
                    az0, az1 = min(wz0, wz), max(wz0, wz)
                new_rx = max(4, int(round((ax1 - ax0) * 0.5)))
                new_rz = new_rx if uniform else max(4, int(round((az1 - az0) * 0.5)))
                set_center(int(round((ax0 + ax1) * 0.5)), int(round((az0 + az1) * 0.5)))
                set_radii(new_rx, new_rz)
        else:
            west, east = drag['west0'], drag['east0']
            north, south = drag['north0'], drag['south0']
            if 'e' in m:
                east = max(west + 8, int(round(wx)))
            if 'w' in m:
                west = min(east - 8, int(round(wx)))
            if 's' in m:
                south = max(north + 8, int(round(wz)))
            if 'n' in m:
                north = min(south - 8, int(round(wz)))
            new_rx = max(4, int(round((east - west) * 0.5)))
            new_rz = max(4, int(round((south - north) * 0.5)))
            if uniform:
                r_eq = new_rx if m in ('e', 'w') else (new_rz if m in ('n', 's') else max(new_rx, new_rz))
                new_rx = new_rz = r_eq
                if 'w' in m and 'e' not in m:
                    west = east - 2 * r_eq
                elif 'e' in m:
                    east = west + 2 * r_eq
                else:
                    c_x = (west + east) * 0.5
                    west, east = c_x - r_eq, c_x + r_eq
                if 'n' in m and 's' not in m:
                    north = south - 2 * r_eq
                elif 's' in m:
                    south = north + 2 * r_eq
                else:
                    c_z = (north + south) * 0.5
                    north, south = c_z - r_eq, c_z + r_eq
            set_center(int(round((west + east) * 0.5)), int(round((north + south) * 0.5)))
            set_radii(new_rx, new_rz)
        update_cursor_readout(e.x, e.y)

    def on_b1_release(e):
        if drag['mode'] == 'new' and not drag['moved']:
            set_center(int(round(drag['wx0'])), int(round(drag['wz0'])))
        drag['mode'] = None

    def on_pan_press(e):
        drag.update({'mode': 'pan', 'x0': e.x, 'y0': e.y,
                     'pan_cx': state['view_cx'], 'pan_cz': state['view_cz']})
        canvas.configure(cursor='fleur')

    def on_pan_motion(e):
        if drag['mode'] != 'pan':
            return
        dx, dy = e.x - drag['x0'], e.y - drag['y0']
        state['view_cx'] = drag['pan_cx'] - dx * state['bpp']
        state['view_cz'] = drag['pan_cz'] - dy * state['bpp']
        redraw_overlay()

    def on_pan_release(e):
        if drag['mode'] == 'pan':
            drag['mode'] = None
            canvas.configure(cursor='crosshair')
            schedule_preview(40)

    def on_motion(e):
        update_cursor_readout(e.x, e.y)
        if drag['mode'] is None:
            canvas.configure(cursor=cursor_for_mode(hit_test(e.x, e.y)))

    def on_wheel(e):
        factor = 1.0 / 1.25 if e.delta > 0 else 1.25
        zoom_at(factor, e.x, e.y)

    def on_canvas_configure(e):
        old_w, old_h = state['canvas_size']
        if abs(e.width - old_w) < 2 and abs(e.height - old_h) < 2:
            return
        state['canvas_size'] = (e.width, e.height)
        reposition_map_item()
        schedule_overlay(25)
        if state['exporting']:
            if state['after_id'] is not None:
                root.after_cancel(state['after_id'])
                state['after_id'] = None
            state['preview_deferred'] = True
        else:
            schedule_preview(250)

    canvas.bind('<ButtonPress-1>', on_b1_press)
    canvas.bind('<B1-Motion>', on_b1_motion)
    canvas.bind('<ButtonRelease-1>', on_b1_release)
    canvas.bind('<ButtonPress-3>', on_pan_press)
    canvas.bind('<B3-Motion>', on_pan_motion)
    canvas.bind('<ButtonRelease-3>', on_pan_release)
    canvas.bind('<ButtonPress-2>', on_pan_press)
    canvas.bind('<B2-Motion>', on_pan_motion)
    canvas.bind('<ButtonRelease-2>', on_pan_release)
    canvas.bind('<Motion>', on_motion)
    canvas.bind('<MouseWheel>', on_wheel)
    canvas.bind('<Configure>', on_canvas_configure)

    # ---- Callbacks der Eingabefelder & Buttons --------------------------
    def _default_out_for(world_dir):
        wname = os.path.basename(os.path.normpath(world_dir))
        safe = ''.join(ch for ch in wname if ch not in '<>:"/\\|?*').strip() or 'MinecraftMap'
        cm = find_thezone_custom_maps()
        if cm:
            return os.path.join(cm, safe, safe + '.glb')
        return os.path.join(os.path.expanduser('~'), 'Desktop', safe + '.glb')

    def pick_world():
        d = filedialog.askdirectory(initialdir=saves if os.path.isdir(saves) else None,
                                    title=t('dlg_world_title'))
        if not d:
            return
        resolved, wstat, wdetail = inspect_world_dir(d, v['dim'].get())
        if wstat == 'sub_region':
            d = resolved
        elif wstat == 'is_saves_root':
            messagebox.showwarning(t('dlg_err'), t('err_world_is_saves', wdetail))
        v['world'].set(d)
        state['world_meta_cache'] = {}
        state['last_render_key'] = None
        if not v['out'].get().strip() or v['out'].get().strip() == state['auto_out']:
            auto_p = _default_out_for(d)
            state['auto_out'] = auto_p
            v['out'].set(auto_p)
        load_world_meta()
        load_player(center_view=True)

    def pick_out():
        f = filedialog.asksaveasfilename(defaultextension='.glb', filetypes=[('glTF Binary', '*.glb')])
        if f:
            state['auto_out'] = None
            v['out'].set(f)

    def pick_thezone_out():
        cm = find_thezone_custom_maps()
        if not cm:
            chosen = filedialog.askdirectory(title=t('dlg_zone_dir'))
            if not chosen:
                return
            cm = os.path.join(chosen, 'custom_maps') if os.path.basename(chosen).lower() == 'the zone fpv' else chosen
        wname = os.path.basename(os.path.normpath(v['world'].get())) if v['world'].get() else 'MinecraftMap'
        default_name = ''.join(ch for ch in wname if ch not in '<>:"/\\|?*').strip() or 'MinecraftMap'
        name = simpledialog.askstring(t('dlg_zone_name_title'), t('dlg_zone_name_msg'),
                                      initialvalue=default_name, parent=root)
        if not name:
            return
        name = ''.join(ch for ch in name if ch not in '<>:"/\\|?*').strip()
        if name.lower().endswith('.glb'):
            name = name[:-4].strip()
        if not name:
            return
        state['auto_out'] = None
        v['out'].set(os.path.join(cm, name, name + '.glb'))

    def pick_jar():
        f = filedialog.askopenfilename(filetypes=[('Minecraft Client', '*.jar')])
        if f:
            v['jar'].set(f)
            use_tex.set(True)

    def load_player(center_view=True):
        pos = player_position(v['world'].get())
        state['player_pos'] = pos
        if pos:
            set_center(pos[0], pos[2])
            q.put(t('log_player', *pos))
            if center_view:
                fit_selection()
        else:
            q.put(t('log_no_player'))
            if center_view and state['world_bounds']:
                _, _, _, _, mx, mz = state['world_bounds']
                set_center(mx, mz)
                fit_selection()
            else:
                redraw_overlay()
                schedule_preview(30)

    def use_world_center():
        if not state['world_bounds']:
            load_world_meta()
        wb = state['world_bounds']
        if not wb:
            messagebox.showinfo(t('dlg_wmid_title'), t('msg_no_regs'))
            return
        set_center(wb[4], wb[5])
        fit_selection()

    def on_lock_toggle():
        if lock_ratio.get():
            ent_rz.configure(state='disabled')
            set_radii(parse_int(v['rx'], 96), parse_int(v['rx'], 96))
        else:
            ent_rz.configure(state='normal')

    def on_area_edit(*_):
        if state['in_sync']:
            return
        state['in_sync'] = True
        rx = parse_int(v['rx'], -1)
        if lock_ratio.get() and rx >= 1:
            v['rz'].set(str(rx))
        rz = parse_int(v['rz'], -1)
        top_r = max(rx, rz)
        if 16 <= top_r <= 512:
            rad_scale.set(top_r)
        state['in_sync'] = False
        update_size_label()
        redraw_overlay()

    def on_scale_move(val):
        if state['in_sync']:
            return
        was_eq = (parse_int(v['rx'], 96) == parse_int(v['rz'], 96))
        nr = int(round(float(val)))
        state['in_sync'] = True
        v['rx'].set(str(nr))
        if lock_ratio.get() or was_eq:
            v['rz'].set(str(nr))
        state['in_sync'] = False
        update_size_label()
        redraw_overlay()

    def apply_lang():
        root.title(t('title'))
        subtitle_lbl.configure(text=t('subtitle'))
        btn_de.configure(style='LangActive.TButton' if state['lang'] == 'de' else 'Lang.TButton')
        btn_en.configure(style='LangActive.TButton' if state['lang'] == 'en' else 'Lang.TButton')
        sec1_lbl.configure(text=t('sec_world'))
        lbl_world.configure(text=t('lbl_world'))
        lbl_dim.configure(text=t('lbl_dim'))
        refresh_world_badge()
        sec2_lbl.configure(text=t('sec_area'))
        lbl_shape.configure(text=t('lbl_shape'))
        rb_rect.configure(text=t('shape_rect'))
        rb_round.configure(text=t('shape_round'))
        chk_lock.configure(text=t('lock_11'))
        lbl_center.configure(text=t('lbl_center'))
        btn_player.configure(text=t('btn_player'))
        btn_wmid.configure(text=t('btn_wmid'))
        lbl_rad.configure(text=t('lbl_rad'))
        lbl_ym.configure(text=t('lbl_ym'))
        lbl_scale.configure(text=t('lbl_scale'))
        sec3_lbl.configure(text=t('sec_look'))
        chk_water.configure(text=t('chk_water'))
        chk_tex.configure(text=t('chk_tex'))
        chk_det.configure(text=t('chk_detailed'))
        lbl_jar.configure(text=t('lbl_jar'))
        sec4_lbl.configure(text=t('sec_out'))
        lbl_out.configure(text=t('lbl_out'))
        zone_pick_btn.configure(text=t('btn_zone'))
        zone_hint_lbl.configure(text=t('zone_hint'))
        btn.configure(text=t('btn_cancel') if state['exporting'] else t('btn_build'))
        p_title_lbl.configure(text=t('preview_title'))
        btn_fit_sel.configure(text=t('btn_fit_sel'))
        btn_fit_pl.configure(text=t('btn_fit_pl'))
        btn_fit_all.configure(text=t('btn_fit_all'))
        p_help_lbl.configure(text=t('preview_help'))
        set_p_status(state['p_status_key'], state['p_status_arg'])
        update_size_label()
        redraw_overlay()

    def set_lang(new_lang):
        if new_lang != state['lang']:
            state['lang'] = new_lang
            apply_lang()

    btn_de.configure(command=lambda: set_lang('de'))
    btn_en.configure(command=lambda: set_lang('en'))

    v['cx'].trace_add('write', on_area_edit)
    v['cz'].trace_add('write', on_area_edit)
    v['rx'].trace_add('write', on_area_edit)
    v['rz'].trace_add('write', on_area_edit)
    v['scale'].trace_add('write', on_area_edit)
    rad_scale.configure(command=on_scale_move)
    shape_var.trace_add('write', lambda *_: (update_size_label(), redraw_overlay()))
    chk_lock.configure(command=on_lock_toggle)

    world_btn.configure(command=pick_world)
    out_pick_btn.configure(command=pick_out)
    zone_pick_btn.configure(command=pick_thezone_out)
    jar_btn.configure(command=pick_jar)
    btn_player.configure(command=lambda: load_player(True))
    btn_wmid.configure(command=use_world_center)
    dim_cb.bind('<<ComboboxSelected>>', lambda e: invalidate_preview(reload_world=True))
    chk_water.configure(command=lambda: invalidate_preview(reload_world=False))
    btn_fit_sel.configure(command=fit_selection)
    btn_fit_pl.configure(command=fit_player)
    btn_fit_all.configure(command=fit_world)
    btn_zout.configure(command=lambda: zoom_at(1.35))
    btn_zin.configure(command=lambda: zoom_at(1.0 / 1.35))

    def poll():
        deadline = time.monotonic() + 0.012
        log_batch = []
        latest_preview = None
        done_seen = False
        try:
            while time.monotonic() < deadline:
                m = q.get_nowait()
                if isinstance(m, tuple):
                    kind = m[0]
                    if kind == '__PREVIEW__':
                        if m[1] == state['gen']:
                            latest_preview = m
                    elif kind == '__PREVIEW_STATUS__':
                        _, gen, key, arg = m
                        if gen == state['gen']:
                            set_p_status(key, arg)
                elif m == '__DONE__':
                    done_seen = True
                else:
                    log_batch.append(m)
        except queue.Empty:
            pass

        if log_batch:
            loglines(log_batch)

        if latest_preview is not None:
            _, gen, ppm, step, hg, wxa, wza, is_final, owx, owz, r_bpp, rw, rh = latest_preview
            if gen == state['gen']:
                try:
                    img = tk.PhotoImage(data=ppm)
                    if step > 1:
                        img = img.zoom(step, step)
                    state['photo'] = img
                    state['img_meta'] = (owx, owz, r_bpp, rw, rh, step, hg, wxa, wza)
                    ix0, iy0 = w2s(owx, owz)
                    canvas.delete('map')
                    canvas.create_image(ix0, iy0, anchor='nw', image=img, tags='map')
                    canvas.tag_lower('map')
                    set_p_status('preview_ready' if is_final else 'preview_refining')
                except tk.TclError:
                    pass

        if done_seen:
            pb.stop()
            state['exporting'] = False
            state['export_proc'] = None
            btn.configure(text=t('btn_build'), state='normal')
            if state['preview_deferred']:
                state['preview_deferred'] = False
                schedule_preview(60)

        root.after(20 if not q.empty() else 50, poll)

    def start():
        if state['exporting']:
            proc = state['export_proc']
            if proc is not None and proc.poll() is None:
                state['export_cancelled'] = True
                try:
                    proc.terminate()
                except Exception:
                    pass
                q.put(t('log_cancelled'))
            return
        try:
            cx, cz = int(v['cx'].get()), int(v['cz'].get())
            rx, rz = int(v['rx'].get()), int(v['rz'].get())
            ymin = None if v['ymin'].get().strip().lower() in ('', 'auto') else int(v['ymin'].get())
            ymax = None if v['ymax'].get().strip().lower() in ('', 'auto') else int(v['ymax'].get())
            scale = float(v['scale'].get().replace(',', '.'))
        except ValueError:
            messagebox.showerror(t('dlg_err'), t('err_nums'))
            return
        if rx < 1 or rz < 1:
            messagebox.showerror(t('dlg_err'), t('err_rad'))
            return
        if not v['world'].get().strip() or not v['out'].get().strip():
            messagebox.showerror(t('dlg_err'), t('err_missing'))
            return

        # 1) Welt-Verzeichnis pruefen
        w_raw = v['world'].get().strip()
        w_res, wstat, wdetail = inspect_world_dir(w_raw, v['dim'].get())
        if wstat == 'sub_region':
            if not messagebox.askyesno(t('dlg_world_sub_title'), t('dlg_world_sub_msg', w_res)):
                return
            v['world'].set(w_res)
            w_res, wstat, wdetail = inspect_world_dir(w_res, v['dim'].get())
        if wstat == 'not_found':
            messagebox.showerror(t('dlg_err'), t('err_world_not_found', w_raw))
            return
        if wstat == 'is_saves_root':
            messagebox.showerror(t('dlg_err'), t('err_world_is_saves', wdetail))
            return
        if wstat == 'invalid_world':
            messagebox.showerror(t('dlg_err'), t('err_world_invalid', w_raw))
            return
        if wstat == 'no_regions':
            messagebox.showerror(t('dlg_err'), t('err_world_no_dim', wdetail))
            return

        # 2) Ausgabepfad & The-Zone-Verzeichnis pruefen
        out_path = v['out'].get().strip()
        out_abs = os.path.abspath(out_path)
        drive = os.path.splitdrive(out_abs)[0]
        if drive and not os.path.exists(drive + os.sep):
            messagebox.showerror(t('dlg_err'), t('err_out_drive', out_abs))
            return

        parent = os.path.dirname(out_abs)
        parent_name = os.path.basename(parent)
        grand_name = os.path.basename(os.path.dirname(parent))
        stem = os.path.splitext(os.path.basename(out_abs))[0] or 'MinecraftMap'
        if parent_name.lower() in ('custom_maps', 'the zone fpv'):
            cm_base = os.path.join(parent, 'custom_maps') if parent_name.lower() == 'the zone fpv' else parent
            fixed = os.path.join(cm_base, stem, stem + '.glb')
            ans = messagebox.askyesnocancel(t('dlg_zfolder_title'), t('dlg_zfolder_msg', fixed))
            if ans is None:
                return
            if ans:
                out_path = fixed
                v['out'].set(out_path)
        elif grand_name.lower() == 'custom_maps' and parent_name != stem:
            fixed = os.path.join(parent, parent_name + '.glb')
            ans = messagebox.askyesnocancel(t('dlg_zfile_title'), t('dlg_zfile_msg', parent_name, fixed))
            if ans is None:
                return
            if ans:
                out_path = fixed
                v['out'].set(out_path)
        elif grand_name.lower() != 'custom_maps':
            cm_det = find_thezone_custom_maps()
            if cm_det:
                suggested = os.path.join(cm_det, stem, stem + '.glb')
                ans = messagebox.askyesnocancel(t('dlg_not_zone_title'),
                                                t('dlg_not_zone_switch_msg', out_abs, suggested))
                if ans is None:
                    return
                if ans:
                    out_path = suggested
                    v['out'].set(out_path)
            else:
                if not messagebox.askyesno(t('dlg_not_zone_title'), t('dlg_not_zone_confirm_msg', out_abs)):
                    return

        if max(rx, rz) > 400:
            if not messagebox.askyesno(t('dlg_big_title'), t('dlg_big_msg')):
                return

        pos = player_position(v['world'].get())
        if pos and max(abs(pos[0] - cx), abs(pos[2] - cz)) > max(rx, rz) + 256:
            if messagebox.askyesno(t('dlg_far_title'), t('dlg_far_msg', cx, cz, pos[0], pos[2])):
                cx, cz = pos[0], pos[2]
                set_center(cx, cz)

        jar = v['jar'].get() if use_tex.get() and v['jar'].get() else None
        cur_lang = state['lang']
        cur_shape = shape_var.get()
        cur_det = detailed_blocks.get()
        if state['after_id'] is not None:
            root.after_cancel(state['after_id'])
            state['after_id'] = None
            state['preview_deferred'] = True
        elif state['p_status_key'] in ('preview_loading', 'preview_refining'):
            state['preview_deferred'] = True
        state['gen'] += 1
        state['export_cancelled'] = False
        state['exporting'] = True
        btn.configure(text=t('btn_cancel'), state='normal')
        pb.start(12)

        script_path = os.path.abspath(__file__)
        cmd = [sys.executable, '-B', '-u', script_path, v['world'].get().strip(), '-o', out_path,
               '--box', str(cx - rx), str(cz - rz), str(cx + rx - 1), str(cz + rz - 1),
               '--dim', v['dim'].get(), '--scale', str(scale),
               '--shape', cur_shape, '--lang', cur_lang]
        if ymin is not None:
            cmd += ['--ymin', str(ymin)]
        if ymax is not None:
            cmd += ['--ymax', str(ymax)]
        if not water.get():
            cmd.append('--no-water')
        if jar:
            cmd += ['--jar', jar]
        if cur_det:
            cmd.append('--detailed-blocks')

        cflags = 0x08000000 if sys.platform == 'win32' else 0
        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace', bufsize=1,
                creationflags=cflags)
        except Exception as e:
            state['exporting'] = False
            pb.stop()
            btn.configure(text=t('btn_build'), state='normal')
            q.put(tr(cur_lang, 'log_err', e))
            return
        state['export_proc'] = proc

        def work():
            saw_err = False
            try:
                for line in proc.stdout:
                    s = line.rstrip('\r\n')
                    if s.startswith(('FEHLER:', 'ERROR:')):
                        saw_err = True
                    q.put(s)
                rc = proc.wait()
                if rc not in (0, None) and not state['export_cancelled'] and not saw_err:
                    q.put(tr(cur_lang, 'log_err', 'Exit-Code %d' % rc))
            except Exception as e:
                q.put(tr(cur_lang, 'log_err', e))
            finally:
                try:
                    proc.stdout.close()
                except Exception:
                    pass
                q.put('__DONE__')
        threading.Thread(target=work, daemon=True).start()

    def on_close():
        proc = state['export_proc']
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', on_close)
    btn.configure(command=start)
    apply_lang()
    logline(t('log_init'))
    poll()
    if _test_close_ms is not None:
        root.after(_test_close_ms, on_close)
    root.mainloop()


# =============================================================================
# CLI
# =============================================================================

def main():
    if len(sys.argv) == 1:
        run_gui()
        return
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        except Exception:
            pass
    ap = argparse.ArgumentParser(description='Minecraft Java world (1.2.1 - 1.21+) -> .glb map for The Zone FPV Simulator')
    ap.add_argument('--version', action='version', version='mc2zone ' + __version__)
    ap.add_argument('world', help='Path to Minecraft world folder (containing level.dat)')
    ap.add_argument('-o', '--out', required=True, help='Output .glb path')
    ap.add_argument('--center', nargs=2, type=int, metavar=('X', 'Z'),
                    help='Center coordinate (default: player position)')
    ap.add_argument('--radius', type=int, default=96, help='X radius (or both if --radius-z omitted)')
    ap.add_argument('--radius-z', type=int, default=None, help='Separate Z radius for non-square areas')
    ap.add_argument('--box', nargs=4, type=int, metavar=('X1', 'Z1', 'X2', 'Z2'), help='Use box instead of center/radius')
    ap.add_argument('--shape', choices=('rect', 'round'), default='rect', help='Export shape (rect or round/ellipse)')
    ap.add_argument('--detailed-blocks', action='store_true', help='Export 3D stairs, slabs, fences, walls & gates')
    ap.add_argument('--ymin', type=int)
    ap.add_argument('--ymax', type=int)
    ap.add_argument('--dim', choices=list(DIMENSIONS), default='overworld')
    ap.add_argument('--scale', type=float, default=1.0, help='Meters per block (default 1.0)')
    ap.add_argument('--no-water', action='store_true')
    ap.add_argument('--jar', help='Minecraft client .jar for textures ("auto" = auto-detect)')
    ap.add_argument('--lang', choices=('de', 'en'), default=detect_default_lang(), help='Log language (de/en)')
    a = ap.parse_args()
    if a.box:
        x1, z1, x2, z2 = a.box
    else:
        c = a.center or (player_position(a.world) or (0, 0, 0))[::2]
        rz = a.radius if a.radius_z is None else a.radius_z
        x1, z1, x2, z2 = c[0] - a.radius, c[1] - rz, c[0] + a.radius - 1, c[1] + rz - 1
    jar = find_minecraft_jar() if a.jar == 'auto' else a.jar
    try:
        convert(a.world, a.out, x1, z1, x2, z2, a.ymin, a.ymax, a.dim, a.scale,
                not a.no_water, jar or None, shape=a.shape, detailed_blocks=a.detailed_blocks, lang=a.lang)
    except Exception as e:
        print(tr(a.lang, 'log_err', e), flush=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
