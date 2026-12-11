#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kkml_gui.py — Interface graphique (tkinter, bibliothèque standard) pour
piloter les outils KKML sans ligne de commande, par onglets.

Onglets :
    - kkml2svg : rendu SVG / lecteur HTML (--player, --focus, --events-map...) ;
    - kkml2pdf / kkml2mid : exports PDF et MIDI (instrument GM en liste) ;
    - KKML -> KKML : clean, beautify, double, halve, expand (entrée, -n, -o) ;
    - assemblage : split (medley -> un .kkml par morceau) et merge
      (plusieurs .kkml -> compilation) ;
    - Portama <-> KKML : portama2kkml (JSON -> KKML) et kkml2portama
      (KKML -> JSON).

Chaque onglet construit sa ligne de commande, exécutée en sous-processus avec
le journal en direct (commun, en bas de la fenêtre).

Usage :
    python3 kkml_gui.py

Dépendance : tkinter (inclus avec Python, avec interface graphique).
Les fonctions construire_commande* sont utilisables hors interface, sans
tkinter.
"""

import os
import sys
import subprocess
import threading

os.environ.setdefault("TK_SILENCE_DEPRECATION", "1")   # Tk système déprécié (macOS)

ICI = os.path.dirname(os.path.abspath(__file__))

SCRIPTS_EMBEDDED = {}   # rempli par build_portable.py (version portable)
_DIR_SCRIPTS = None

LAYOUTS = ["vertical", "horizontal", "nomura", "chindami", "tuto", "mega"]
LAYOUTS_PDF = ["nomura", "chindami", "mega"]
KINSOKU = ["simple", "strict", "off"]
AUTO_LAYOUT = "auto (@layout du fichier)"
AUTO_KINSOKU = "auto (@kinsoku du fichier)"
AUTO_PDF = "auto (@layout du fichier, page fixe requise)"
OUTILS_KKML = ["clean", "beautify", "double", "halve", "expand"]
ENGINES = ["rsvg-convert", "inkscape", "cairosvg"]
MERGERS = ["pypdf", "pdfunite", "gs"]
PORTAMA_JSON2KKML = "portama2kkml (JSON Portama -> KKML)"
PORTAMA_KKML2JSON = "kkml2portama (KKML -> JSON Portama)"

GM_INSTRUMENTS = (
    "Acoustic Grand Piano", "Bright Acoustic Piano", "Electric Grand Piano",
    "Honky-tonk Piano", "Electric Piano 1", "Electric Piano 2", "Harpsichord",
    "Clavinet", "Celesta", "Glockenspiel", "Music Box", "Vibraphone", "Marimba",
    "Xylophone", "Tubular Bells", "Dulcimer", "Drawbar Organ", "Percussive Organ",
    "Rock Organ", "Church Organ", "Reed Organ", "Accordion", "Harmonica",
    "Tango Accordion", "Acoustic Guitar (nylon)", "Acoustic Guitar (steel)",
    "Electric Guitar (jazz)", "Electric Guitar (clean)", "Electric Guitar (muted)",
    "Overdriven Guitar", "Distortion Guitar", "Guitar harmonics", "Acoustic Bass",
    "Electric Bass (finger)", "Electric Bass (pick)", "Fretless Bass", "Slap Bass 1",
    "Slap Bass 2", "Synth Bass 1", "Synth Bass 2", "Violin", "Viola", "Cello",
    "Contrabass", "Tremolo Strings", "Pizzicato Strings", "Orchestral Harp",
    "Timpani", "String Ensemble 1", "String Ensemble 2", "SynthStrings 1",
    "SynthStrings 2", "Choir Aahs", "Voice Oohs", "Synth Voice", "Orchestra Hit",
    "Trumpet", "Trombone", "Tuba", "Muted Trumpet", "French Horn", "Brass Section",
    "SynthBrass 1", "SynthBrass 2", "Soprano Sax", "Alto Sax", "Tenor Sax",
    "Baritone Sax", "Oboe", "English Horn", "Bassoon", "Clarinet", "Piccolo",
    "Flute", "Recorder", "Pan Flute", "Blown Bottle", "Shakuhachi", "Whistle",
    "Ocarina", "Lead 1 (square)", "Lead 2 (sawtooth)", "Lead 3 (calliope)",
    "Lead 4 (chiff)", "Lead 5 (charang)", "Lead 6 (voice)", "Lead 7 (fifths)",
    "Lead 8 (bass + lead)", "Pad 1 (new age)", "Pad 2 (warm)", "Pad 3 (polysynth)",
    "Pad 4 (choir)", "Pad 5 (bowed)", "Pad 6 (metallic)", "Pad 7 (halo)",
    "Pad 8 (sweep)", "FX 1 (rain)", "FX 2 (soundtrack)", "FX 3 (crystal)",
    "FX 4 (atmosphere)", "FX 5 (brightness)", "FX 6 (goblins)", "FX 7 (echoes)",
    "FX 8 (sci-fi)", "Sitar", "Banjo", "Shamisen", "Koto", "Kalimba", "Bag pipe",
    "Fiddle", "Shanai", "Tinkle Bell", "Agogo", "Steel Drums", "Woodblock",
    "Taiko Drum", "Melodic Tom", "Synth Drum", "Reverse Cymbal", "Guitar Fret Noise",
    "Breath Noise", "Seashore", "Bird Tweet", "Telephone Ring", "Helicopter",
    "Applause", "Gunshot",
)
AUTO_PROGRAM = "auto (défaut : 106 — Shamisen)"


def programme_depuis_choix(choix):
    """Numéro 0-based de l'instrument GM choisi ("106 — Shamisen" -> 106),
    None pour le choix auto."""
    if not choix or choix == AUTO_PROGRAM:
        return None
    return int(choix.split(" — ")[0])


def repertoire_scripts():
    """Répertoire contenant les scripts appelés en sous-processus.
    Version portable (SCRIPTS_EMBEDDED non vide) : les scripts embarqués sont
    écrits dans %TEMP%\\kunkunshi_tools_<pid>\\ (supprimé à la fermeture,
    atexit) ; kkml2pdf.py y importe kkml2svg.py depuis ce même dossier."""
    global _DIR_SCRIPTS
    if _DIR_SCRIPTS is None:
        if SCRIPTS_EMBEDDED:
            import atexit
            import shutil
            import tempfile
            rep = os.path.join(tempfile.gettempdir(),
                               f"kunkunshi_tools_{os.getpid()}")
            os.makedirs(rep, exist_ok=True)
            for nom, src in SCRIPTS_EMBEDDED.items():
                with open(os.path.join(rep, nom), "w", encoding="utf-8") as f:
                    f.write(src)
            atexit.register(shutil.rmtree, rep, True)
            _DIR_SCRIPTS = rep
        else:
            _DIR_SCRIPTS = ICI
    return _DIR_SCRIPTS


def changer_extension(sortie, player):
    """Ajuste l'extension de la sortie selon --player : .svg <-> .html.
    Sortie vide ou extension inattendue : inchangée (kkml2svg dérive alors
    le nom de l'entrée : <base>.svg, ou <base>-player.html avec --player)."""
    if not sortie:
        return sortie
    base, ext = os.path.splitext(sortie)
    if player and ext.lower() == ".svg":
        return base + ".html"
    if not player and ext.lower() == ".html":
        return base + ".svg"
    return sortie


def lire_nombre(texte):
    """None si vide, sinon int (ou float si séparateur décimal), ValueError sinon."""
    texte = texte.strip()
    if not texte:
        return None
    if "." in texte or "," in texte:
        return float(texte.replace(",", "."))
    return int(texte)


def _script(scripts_dir, nom):
    if scripts_dir is None:
        scripts_dir = repertoire_scripts()
    return os.path.join(scripts_dir, nom)


def construire_commande(entree, sortie=None, layout=None, cols=None, kinsoku=None,
                        focus=None, focus_color=None, events_map=None,
                        player=False, samples=None, scripts_dir=None):
    """Construit la ligne de commande kkml2svg.py (onglet kkml2svg).

    entree : fichier .kkml ; sortie : -o (None = nom dérivé de l'entrée) ;
    layout : un de LAYOUTS (None = @layout du fichier) ; cols : -c (None =
    défaut) ; kinsoku : un de KINSOKU (None = @kinsoku du fichier) ; focus :
    -F (layout tuto) ; focus_color : --focus-color ; events_map :
    --events-map ; player : --player ; samples : --samples DIR."""
    cmd = [sys.executable, _script(scripts_dir, "kkml2svg.py"), entree]
    if sortie:
        cmd += ["-o", sortie]
    if cols is not None:
        cmd += ["-c", str(cols)]
    if layout:
        cmd += ["-l", layout]
    if kinsoku:
        cmd += ["--kinsoku", kinsoku]
    if focus:
        cmd += ["-F", focus]
    if focus_color:
        cmd += ["--focus-color", focus_color]
    if events_map:
        cmd += ["--events-map", events_map]
    if player:
        cmd.append("--player")
    if samples:
        cmd += ["--samples", samples]
    return cmd


def construire_commande_kkml(nom, entree, sortie=None, dry_run=False, scripts_dir=None):
    """Ligne de commande d'un outil KKML -> KKML (onglet « KKML -> KKML »).

    nom : un de OUTILS_KKML (script kkml_<nom>.py) ; entree : fichier .kkml ;
    sortie : -o (None = stdout avec -n, ou écrasement en place sans -n) ;
    dry_run : -n."""
    if nom not in OUTILS_KKML:
        raise ValueError(f"outil inconnu : {nom!r} (attendu : {OUTILS_KKML})")
    cmd = [sys.executable, _script(scripts_dir, f"kkml_{nom}.py"), entree]
    if dry_run:
        cmd.append("-n")
    if sortie:
        cmd += ["-o", sortie]
    return cmd


def construire_commande_clean(entree, sortie=None, dry_run=False, scripts_dir=None):
    """Ligne de commande kkml_clean.py (cas particulier de construire_commande_kkml)."""
    return construire_commande_kkml("clean", entree, sortie=sortie, dry_run=dry_run,
                                   scripts_dir=scripts_dir)


def construire_commande_split(entree, sortie=None, dry_run=False, scripts_dir=None):
    """Ligne de commande kkml_split.py (onglet assemblage).

    entree : .kkml (medley ou morceau) ; sortie : -o = base de sortie
    (<base>-<n>.kkml, défaut : base de l'entrée) ; dry_run : -n (stdout)."""
    cmd = [sys.executable, _script(scripts_dir, "kkml_split.py"), entree]
    if dry_run:
        cmd.append("-n")
    if sortie:
        cmd += ["-o", sortie]
    return cmd


def construire_commande_merge(entrees, sortie=None, titre=None, scripts_dir=None):
    """Ligne de commande kkml_merge.py (onglet assemblage).

    entrees : liste de fichiers .kkml, dans l'ordre des morceaux ; sortie :
    -o (None = stdout) ; titre : -t (@title de la compilation)."""
    if not entrees:
        raise ValueError("aucun fichier d'entrée")
    cmd = [sys.executable, _script(scripts_dir, "kkml_merge.py")] + list(entrees)
    if sortie:
        cmd += ["-o", sortie]
    if titre:
        cmd += ["-t", titre]
    return cmd


def construire_commande_pdf(entree, sortie=None, layout=None, cols=None, engine=None,
                            merger=None, keep_temp=None, scripts_dir=None):
    """Ligne de commande kkml2pdf.py (onglet kkml2pdf).

    layout : un de LAYOUTS_PDF (None = @layout du fichier) ; engine : --engine
    (None = auto) ; merger : --merger (None = auto) ; keep_temp : --keep-temp DIR."""
    cmd = [sys.executable, _script(scripts_dir, "kkml2pdf.py"), entree]
    if sortie:
        cmd += ["-o", sortie]
    if cols is not None:
        cmd += ["-c", str(cols)]
    if layout:
        cmd += ["-l", layout]
    if engine:
        cmd += ["--engine", engine]
    if merger:
        cmd += ["--merger", merger]
    if keep_temp:
        cmd += ["--keep-temp", keep_temp]
    return cmd


def construire_commande_mid(entree, sortie=None, cols=None, ppq=None, program=None,
                            channel=None, speed=None, scripts_dir=None):
    """Ligne de commande kkml2mid.py (onglet kkml2mid).

    ppq : --ppq (ticks par noire) ; program : --program (0-based) ;
    channel : --channel (0..15) ; speed : --speed BPM (None = @speed)."""
    cmd = [sys.executable, _script(scripts_dir, "kkml2mid.py"), entree]
    if sortie:
        cmd += ["-o", sortie]
    if cols is not None:
        cmd += ["-c", str(cols)]
    if ppq is not None:
        cmd += ["--ppq", str(ppq)]
    if program is not None:
        cmd += ["--program", str(program)]
    if channel is not None:
        cmd += ["--channel", str(channel)]
    if speed is not None:
        cmd += ["--speed", str(speed)]
    return cmd


def construire_commande_portama(direction, entree, sortie=None, scripts_dir=None):
    """Ligne de commande de conversion Portama (onglet « Portama <-> KKML »).

    direction : PORTAMA_JSON2KKML (portama2kkml.py, entree .json) ou
    PORTAMA_KKML2JSON (kkml2portama.py, entree .kkml) ; sortie : -o."""
    if direction == PORTAMA_JSON2KKML:
        script = "portama2kkml.py"
    elif direction == PORTAMA_KKML2JSON:
        script = "kkml2portama.py"
    else:
        raise ValueError(f"direction inconnue : {direction!r}")
    cmd = [sys.executable, _script(scripts_dir, script), entree]
    if sortie:
        cmd += ["-o", sortie]
    return cmd


def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext

    class OngletKkml2svg(ttk.Frame):
        """Onglet kkml2svg : champs d'options ; commande() -> ligne de commande."""

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_layout = tk.StringVar()
            self.var_cols = tk.StringVar()
            self.var_kinsoku = tk.StringVar()
            self.var_player = tk.BooleanVar(value=False)
            self.var_samples = tk.StringVar()
            self.var_focus = tk.StringVar()
            self.var_focus_color = tk.StringVar()
            self.var_events = tk.StringVar()
            self._layout_avant_player = None
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Fichier .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_entree, width=52).grid(row=0, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_entree).grid(row=0, column=2, **pad)

            ttk.Label(self, text="Sortie :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_sortie).grid(row=1, column=2, **pad)
            ttk.Label(self, text="vide = nom dérivé de l'entrée (.svg, ou -player.html avec --player)",
                      foreground="gray").grid(row=2, column=1, sticky="w")

            ttk.Label(self, text="Layout :").grid(row=3, column=0, sticky="w", **pad)
            self.combo_layout = ttk.Combobox(self, textvariable=self.var_layout, state="readonly",
                                             values=[AUTO_LAYOUT] + LAYOUTS, width=24)
            self.combo_layout.current(0)
            self.combo_layout.grid(row=3, column=1, sticky="w", **pad)

            ttk.Label(self, text="Cellules par dan (-c) :").grid(row=4, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_cols, width=8).grid(row=4, column=1, sticky="w", **pad)

            ttk.Label(self, text="Kinsoku :").grid(row=5, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_kinsoku, state="readonly",
                                 values=[AUTO_KINSOKU] + KINSOKU, width=24)
            combo.current(0)
            combo.grid(row=5, column=1, sticky="w", **pad)

            ttk.Checkbutton(self, text="--player (lecteur HTML, layout tuto)",
                            variable=self.var_player).grid(row=6, column=1, sticky="w", **pad)
            self.var_player.trace_add("write", self._on_player)

            ttk.Label(self, text="--samples DIR :").grid(row=7, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_samples, width=52).grid(row=7, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_samples).grid(row=7, column=2, **pad)

            ttk.Label(self, text="--focus (-F, tuto) :").grid(row=8, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_focus, width=20).grid(row=8, column=1, sticky="w", **pad)
            ttk.Label(self, text="couleur :").grid(row=8, column=1, sticky="e", padx=(200, 0))
            ttk.Entry(self, textvariable=self.var_focus_color, width=12).grid(row=8, column=2, sticky="w", **pad)

            ttk.Label(self, text="--events-map :").grid(row=9, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_events, width=52).grid(row=9, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_events).grid(row=9, column=2, **pad)

            self.columnconfigure(1, weight=1)

        def _on_player(self, *args):
            if self.var_player.get():
                if self.var_layout.get() != "tuto":
                    self._layout_avant_player = self.var_layout.get()
                self.var_layout.set("tuto")
                self.combo_layout.config(state="disabled")
                self.var_sortie.set(changer_extension(self.var_sortie.get(), True))
            else:
                if self._layout_avant_player:
                    self.var_layout.set(self._layout_avant_player)
                    self._layout_avant_player = None
                self.combo_layout.config(state="readonly")
                self.var_sortie.set(changer_extension(self.var_sortie.get(), False))

        def _choisir_entree(self):
            chemin = filedialog.askopenfilename(
                title="Fichier KKML source",
                filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if not chemin:
                return
            self.var_entree.set(chemin)
            if not self.var_sortie.get():
                base = os.path.splitext(chemin)[0]
                self.var_sortie.set(base + ("-player.html" if self.var_player.get() else ".svg"))

        def _choisir_sortie(self):
            entree = self.var_entree.get()
            initial = os.path.splitext(entree)[0] if entree else ""
            chemin = filedialog.asksaveasfilename(
                title="Fichier de sortie", initialfile=initial,
                defaultextension=".svg",
                filetypes=[("SVG", "*.svg"), ("HTML", "*.html"), ("Tous", "*.*")])
            if chemin:
                self.var_sortie.set(chemin)

        def _choisir_samples(self):
            chemin = filedialog.askdirectory(title="Dossier des échantillons (C05/B05/A05.mp3)")
            if chemin:
                self.var_samples.set(chemin)

        def _choisir_events(self):
            chemin = filedialog.asksaveasfilename(
                title="Carte d'événements", defaultextension=".json",
                filetypes=[("JSON", "*.json"), ("Tous", "*.*")])
            if chemin:
                self.var_events.set(chemin)

        def _entree_valide(self, var):
            chemin = var.get().strip()
            if not chemin or not os.path.isfile(chemin):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier valide.")
                return None
            return chemin

        def commande(self):
            entree = self._entree_valide(self.var_entree)
            if entree is None:
                return None
            try:
                cols = lire_nombre(self.var_cols.get())
            except ValueError:
                messagebox.showerror("Erreur", "Cellules par dan : un nombre, par ex. 8.")
                return None
            if cols is not None and cols <= 0:
                messagebox.showerror("Erreur", "Cellules par dan : un entier positif.")
                return None
            layout = self.var_layout.get()
            if layout == AUTO_LAYOUT:
                layout = None
            kinsoku = self.var_kinsoku.get()
            if kinsoku == AUTO_KINSOKU:
                kinsoku = None
            return construire_commande(
                entree,
                sortie=self.var_sortie.get().strip() or None,
                layout=layout, cols=cols, kinsoku=kinsoku,
                focus=self.var_focus.get().strip() or None,
                focus_color=self.var_focus_color.get().strip() or None,
                events_map=self.var_events.get().strip() or None,
                player=self.var_player.get(),
                samples=self.var_samples.get().strip() or None,
            )

    class OngletKkmlKkml(ttk.Frame):
        """Onglet « KKML -> KKML » : clean / beautify / double / halve / expand."""

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_outil = tk.StringVar()
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_dry = tk.BooleanVar(value=False)
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Outil :").grid(row=0, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_outil, state="readonly",
                                 values=OUTILS_KKML, width=24)
            combo.current(0)
            combo.grid(row=0, column=1, sticky="w", **pad)

            ttk.Label(self, text="Fichier .kkml :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_entree, width=52).grid(row=1, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_entree).grid(row=1, column=2, **pad)

            ttk.Label(self, text="Sortie (-o) :").grid(row=2, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_sortie, width=52).grid(row=2, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_sortie).grid(row=2, column=2, **pad)
            ttk.Label(self, text="vide = -n vers stdout, ou écrasement en place sans -n",
                      foreground="gray").grid(row=3, column=1, sticky="w")

            ttk.Checkbutton(self, text="-n / --dry-run (mode test, sans écraser l'original)",
                            variable=self.var_dry).grid(row=4, column=1, sticky="w", **pad)

            self.columnconfigure(1, weight=1)

        def _choisir_entree(self):
            chemin = filedialog.askopenfilename(
                title="Fichier KKML", filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if chemin:
                self.var_entree.set(chemin)

        def _choisir_sortie(self):
            chemin = filedialog.asksaveasfilename(
                title="Fichier de sortie", defaultextension=".kkml",
                filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if chemin:
                self.var_sortie.set(chemin)

        def commande(self):
            entree = self.var_entree.get().strip()
            if not entree or not os.path.isfile(entree):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier .kkml valide.")
                return None
            return construire_commande_kkml(
                self.var_outil.get(), entree,
                sortie=self.var_sortie.get().strip() or None,
                dry_run=self.var_dry.get())

    class OngletAssemblage(ttk.Frame):
        """Onglet assemblage : split (medley -> morceaux) ou merge (morceaux -> medley)."""

        MODE_SPLIT = "split (medley -> un .kkml par morceau)"
        MODE_MERGE = "merge (plusieurs .kkml -> compilation)"

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_mode = tk.StringVar()
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_titre = tk.StringVar()
            self.var_dry = tk.BooleanVar(value=False)
            self.entrees_merge = []
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Opération :").grid(row=0, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_mode, state="readonly",
                                 values=[self.MODE_SPLIT, self.MODE_MERGE], width=40)
            combo.current(0)
            combo.grid(row=0, column=1, sticky="w", **pad)
            self.var_mode.trace_add("write", self._on_mode)

            self.cadre_split = ttk.Frame(self)
            self.cadre_split.grid(row=1, column=0, columnspan=3, sticky="ew")
            ttk.Label(self.cadre_split, text="Fichier .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Entry(self.cadre_split, textvariable=self.var_entree, width=52).grid(row=0, column=1, **pad)
            ttk.Button(self.cadre_split, text="Parcourir...",
                       command=self._choisir_entree).grid(row=0, column=2, **pad)
            ttk.Label(self.cadre_split, text="Base de sortie (-o) :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self.cadre_split, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Label(self.cadre_split, text="vide = base de l'entrée (<base>-<n>.kkml)",
                      foreground="gray").grid(row=2, column=1, sticky="w")
            ttk.Checkbutton(self.cadre_split, text="-n / --dry-run (stdout, sans rien écrire)",
                            variable=self.var_dry).grid(row=3, column=1, sticky="w", **pad)

            self.cadre_merge = ttk.Frame(self)
            ttk.Label(self.cadre_merge, text="Fichiers .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Button(self.cadre_merge, text="Choisir...",
                       command=self._choisir_entrees).grid(row=0, column=1, sticky="w", **pad)
            self.label_entrees = ttk.Label(self.cadre_merge, text="aucun fichier", foreground="gray")
            self.label_entrees.grid(row=0, column=2, sticky="w", **pad)
            ttk.Label(self.cadre_merge, text="Sortie (-o) :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self.cadre_merge, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Label(self.cadre_merge, text="vide = stdout", foreground="gray").grid(row=2, column=1, sticky="w")
            ttk.Label(self.cadre_merge, text="Titre (-t) :").grid(row=3, column=0, sticky="w", **pad)
            ttk.Entry(self.cadre_merge, textvariable=self.var_titre, width=40).grid(row=3, column=1, sticky="w", **pad)

            self.columnconfigure(1, weight=1)
            self._on_mode()

        def _on_mode(self, *args):
            if self.var_mode.get() == self.MODE_MERGE:
                self.cadre_split.grid_remove()
                self.cadre_merge.grid(row=1, column=0, columnspan=3, sticky="ew")
            else:
                self.cadre_merge.grid_remove()
                self.cadre_split.grid(row=1, column=0, columnspan=3, sticky="ew")

        def _choisir_entree(self):
            chemin = filedialog.askopenfilename(
                title="Fichier KKML (medley)", filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if chemin:
                self.var_entree.set(chemin)

        def _choisir_entrees(self):
            chemins = filedialog.askopenfilenames(
                title="Fichiers KKML à fusionner, dans l'ordre des morceaux",
                filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if chemins:
                self.entrees_merge = list(chemins)
                n = len(self.entrees_merge)
                self.label_entrees.config(
                    text=f"{n} fichier{'s' if n > 1 else ''}", foreground="black")

        def commande(self):
            sortie = self.var_sortie.get().strip() or None
            if self.var_mode.get() == self.MODE_MERGE:
                if not self.entrees_merge:
                    messagebox.showerror("Erreur", "Choisissez d'abord les fichiers .kkml à fusionner.")
                    return None
                return construire_commande_merge(self.entrees_merge, sortie=sortie,
                                                titre=self.var_titre.get().strip() or None)
            entree = self.var_entree.get().strip()
            if not entree or not os.path.isfile(entree):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier .kkml valide.")
                return None
            return construire_commande_split(entree, sortie=sortie, dry_run=self.var_dry.get())

    class OngletPdf(ttk.Frame):
        """Onglet kkml2pdf : entrée .kkml, sortie PDF, layout page fixe, moteur/fusion."""

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_layout = tk.StringVar()
            self.var_cols = tk.StringVar()
            self.var_engine = tk.StringVar()
            self.var_merger = tk.StringVar()
            self.var_keep = tk.StringVar()
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Fichier .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_entree, width=52).grid(row=0, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_entree).grid(row=0, column=2, **pad)

            ttk.Label(self, text="Sortie PDF :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_sortie).grid(row=1, column=2, **pad)
            ttk.Label(self, text="vide = <base>.pdf", foreground="gray").grid(row=2, column=1, sticky="w")

            ttk.Label(self, text="Layout :").grid(row=3, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_layout, state="readonly",
                                 values=[AUTO_PDF] + LAYOUTS_PDF, width=24)
            combo.current(0)
            combo.grid(row=3, column=1, sticky="w", **pad)

            ttk.Label(self, text="Cellules par dan (-c) :").grid(row=4, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_cols, width=8).grid(row=4, column=1, sticky="w", **pad)

            ttk.Label(self, text="Moteur SVG->PDF :").grid(row=5, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_engine, state="readonly",
                                 values=["auto"] + ENGINES, width=24)
            combo.current(0)
            combo.grid(row=5, column=1, sticky="w", **pad)

            ttk.Label(self, text="Fusion des pages :").grid(row=6, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_merger, state="readonly",
                                 values=["auto"] + MERGERS, width=24)
            combo.current(0)
            combo.grid(row=6, column=1, sticky="w", **pad)

            ttk.Label(self, text="--keep-temp DIR :").grid(row=7, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_keep, width=52).grid(row=7, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_keep).grid(row=7, column=2, **pad)

            self.columnconfigure(1, weight=1)

        def _choisir_entree(self):
            chemin = filedialog.askopenfilename(
                title="Fichier KKML source", filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if chemin:
                self.var_entree.set(chemin)
                if not self.var_sortie.get():
                    self.var_sortie.set(os.path.splitext(chemin)[0] + ".pdf")

        def _choisir_sortie(self):
            chemin = filedialog.asksaveasfilename(
                title="Fichier PDF de sortie", defaultextension=".pdf",
                filetypes=[("PDF", "*.pdf"), ("Tous", "*.*")])
            if chemin:
                self.var_sortie.set(chemin)

        def _choisir_keep(self):
            chemin = filedialog.askdirectory(title="Dossier des fichiers intermédiaires")
            if chemin:
                self.var_keep.set(chemin)

        def commande(self):
            entree = self.var_entree.get().strip()
            if not entree or not os.path.isfile(entree):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier .kkml valide.")
                return None
            try:
                cols = lire_nombre(self.var_cols.get())
            except ValueError:
                messagebox.showerror("Erreur", "Cellules par dan : un entier, par ex. 8.")
                return None
            if cols is not None and cols <= 0:
                messagebox.showerror("Erreur", "Cellules par dan : un entier positif.")
                return None
            layout = self.var_layout.get()
            if layout == AUTO_PDF:
                layout = None
            engine = self.var_engine.get()
            if engine == "auto":
                engine = None
            merger = self.var_merger.get()
            if merger == "auto":
                merger = None
            return construire_commande_pdf(
                entree, sortie=self.var_sortie.get().strip() or None,
                layout=layout, cols=cols, engine=engine, merger=merger,
                keep_temp=self.var_keep.get().strip() or None)

    class OngletMid(ttk.Frame):
        """Onglet kkml2mid : entrée .kkml, sortie .mid, options MIDI."""

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_cols = tk.StringVar()
            self.var_ppq = tk.StringVar()
            self.var_program = tk.StringVar()
            self.var_channel = tk.StringVar()
            self.var_speed = tk.StringVar()
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Fichier .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_entree, width=52).grid(row=0, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_entree).grid(row=0, column=2, **pad)

            ttk.Label(self, text="Sortie .mid :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_sortie).grid(row=1, column=2, **pad)
            ttk.Label(self, text="vide = <base>.mid", foreground="gray").grid(row=2, column=1, sticky="w")

            ttk.Label(self, text="Cellules par dan (-c) :").grid(row=3, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_cols, width=8).grid(row=3, column=1, sticky="w", **pad)
            ttk.Label(self, text="--ppq :").grid(row=4, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_ppq, width=8).grid(row=4, column=1, sticky="w", **pad)
            ttk.Label(self, text="--program (instrument GM) :").grid(row=5, column=0, sticky="w", **pad)
            self.combo_program = ttk.Combobox(
                self, textvariable=self.var_program, state="readonly", width=36,
                values=[AUTO_PROGRAM] + [f"{i} — {nom}" for i, nom in enumerate(GM_INSTRUMENTS)])
            self.combo_program.current(0)
            self.combo_program.grid(row=5, column=1, sticky="w", **pad)
            ttk.Label(self, text="--channel (0-15) :").grid(row=6, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_channel, width=8).grid(row=6, column=1, sticky="w", **pad)
            ttk.Label(self, text="--speed BPM :").grid(row=7, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_speed, width=8).grid(row=7, column=1, sticky="w", **pad)

            self.columnconfigure(1, weight=1)

        def _choisir_entree(self):
            chemin = filedialog.askopenfilename(
                title="Fichier KKML source", filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
            if chemin:
                self.var_entree.set(chemin)
                if not self.var_sortie.get():
                    self.var_sortie.set(os.path.splitext(chemin)[0] + ".mid")

        def _choisir_sortie(self):
            chemin = filedialog.asksaveasfilename(
                title="Fichier MIDI de sortie", defaultextension=".mid",
                filetypes=[("MIDI", "*.mid"), ("Tous", "*.*")])
            if chemin:
                self.var_sortie.set(chemin)

        def commande(self):
            entree = self.var_entree.get().strip()
            if not entree or not os.path.isfile(entree):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier .kkml valide.")
                return None
            champs = [("cols", "Cellules par dan", self.var_cols),
                      ("ppq", "--ppq", self.var_ppq),
                      ("channel", "--channel", self.var_channel),
                      ("speed", "--speed", self.var_speed)]
            valeurs = {}
            for cle, champ, var in champs:
                try:
                    valeurs[cle] = lire_nombre(var.get())
                except ValueError:
                    messagebox.showerror("Erreur", f"{champ} : un nombre.")
                    return None
            valeurs["program"] = programme_depuis_choix(self.var_program.get())
            return construire_commande_mid(
                entree, sortie=self.var_sortie.get().strip() or None,
                cols=valeurs["cols"], ppq=valeurs["ppq"], program=valeurs["program"],
                channel=valeurs["channel"], speed=valeurs["speed"])

    class OngletPortama(ttk.Frame):
        """Onglet Portama <-> KKML : portama2kkml (JSON->KKML) ou kkml2portama (KKML->JSON)."""

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_direction = tk.StringVar()
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Conversion :").grid(row=0, column=0, sticky="w", **pad)
            combo = ttk.Combobox(self, textvariable=self.var_direction, state="readonly",
                                 values=[PORTAMA_JSON2KKML, PORTAMA_KKML2JSON], width=36)
            combo.current(0)
            combo.grid(row=0, column=1, sticky="w", **pad)

            ttk.Label(self, text="Fichier d'entrée :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_entree, width=52).grid(row=1, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_entree).grid(row=1, column=2, **pad)

            ttk.Label(self, text="Sortie (-o) :").grid(row=2, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_sortie, width=52).grid(row=2, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_sortie).grid(row=2, column=2, **pad)
            ttk.Label(self, text="vide = nom dérivé de l'entrée", foreground="gray").grid(row=3, column=1, sticky="w")

            self.columnconfigure(1, weight=1)

        def _types(self):
            if self.var_direction.get() == PORTAMA_JSON2KKML:
                return [("JSON Portama", "*.json"), ("Tous", "*.*")], ".kkml", [("KKML", "*.kkml")]
            return [("KKML", "*.kkml"), ("Tous", "*.*")], ".json", [("JSON", "*.json")]

        def _choisir_entree(self):
            types, _, _ = self._types()
            chemin = filedialog.askopenfilename(title="Fichier d'entrée", filetypes=types)
            if chemin:
                self.var_entree.set(chemin)

        def _choisir_sortie(self):
            _, ext, types = self._types()
            chemin = filedialog.asksaveasfilename(
                title="Fichier de sortie", defaultextension=ext, filetypes=types + [("Tous", "*.*")])
            if chemin:
                self.var_sortie.set(chemin)

        def commande(self):
            entree = self.var_entree.get().strip()
            if not entree or not os.path.isfile(entree):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier d'entrée valide.")
                return None
            return construire_commande_portama(
                self.var_direction.get(), entree,
                sortie=self.var_sortie.get().strip() or None)

    class KkmlGui(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("kunkunshi_tools")
            self.minsize(760, 560)
            self.geometry("900x640")
            self.notebook = ttk.Notebook(self)
            self.notebook.pack(fill="both", expand=True, padx=4, pady=4)
            self.notebook.add(OngletKkml2svg(self.notebook), text="kkml2svg")
            self.notebook.add(OngletPdf(self.notebook), text="kkml2pdf")
            self.notebook.add(OngletMid(self.notebook), text="kkml2mid")
            self.notebook.add(OngletKkmlKkml(self.notebook), text="KKML -> KKML")
            self.notebook.add(OngletAssemblage(self.notebook), text="split / merge")
            self.notebook.add(OngletPortama(self.notebook), text="Portama <-> KKML")

            bas = ttk.Frame(self, padding=8)
            bas.pack(fill="both", expand=True)
            self.bouton_lancer = ttk.Button(bas, text="Lancer", command=self._lancer)
            self.bouton_lancer.pack(anchor="w", pady=(0, 3))
            self.journal = scrolledtext.ScrolledText(bas, width=80, height=16, state="disabled")
            self.journal.pack(fill="both", expand=True)

        def _ecrire_log(self, texte):
            self.journal.config(state="normal")
            self.journal.insert("end", texte)
            self.journal.see("end")
            self.journal.config(state="disabled")

        def _lancer(self):
            onglet = self.notebook.nametowidget(self.notebook.select())
            commande = onglet.commande()
            if commande is None:
                return
            self._ecrire_log("\n$ " + " ".join(commande) + "\n")
            self.bouton_lancer.config(state="disabled")

            def travail():
                proc = subprocess.Popen(commande, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True)
                for ligne in proc.stdout:
                    self.after(0, self._ecrire_log, ligne)
                proc.wait()
                self.after(0, self._fin, proc.returncode)

            threading.Thread(target=travail, daemon=True).start()

        def _fin(self, code):
            self.bouton_lancer.config(state="normal")
            if code == 0:
                self._ecrire_log("\nTerminé.\n")
                messagebox.showinfo("Terminé", "Terminé sans erreur.")
            else:
                self._ecrire_log(f"\nÉchec (code {code}).\n")
                messagebox.showerror("Échec",
                                     f"Échec (code {code}). Consultez le journal.")

    app = KkmlGui()
    app.update_idletasks()

    def _forcer_rendu():
        # Contournement fenêtre blanche/figée sur macOS (Tk 8.6 système) :
        # bascule -topmost + update() forcés pour déclencher le redessin.
        app.update_idletasks()
        app.update()
        try:
            app.attributes("-topmost", True)
            app.attributes("-topmost", False)
        except tk.TclError:
            pass
        app.update()

    app.after(50, _forcer_rendu)
    app.after(400, _forcer_rendu)

    if sys.platform == "darwin" and tk.TkVersion < 9:
        print(f"kkml_gui: WARNING: Tk {tk.TkVersion} système détecté sur macOS — si la "
              "fenêtre reste blanche ou figée, lancez la GUI avec un Python embarquant "
              "Tk >= 9 (python.org ou Homebrew) : le Tk 8.6 système est déprécié.",
              file=sys.stderr)

    app.mainloop()


if __name__ == "__main__":
    main()
