#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kkml_gui.py — Interface graphique (tkinter, bibliothèque standard) pour
piloter les outils KKML sans ligne de commande, par onglets.

Onglets :
    - kkml2svg : sélection d'un fichier .kkml source et d'une destination ;
      choix du layout, du nombre de cellules par dan, du kinsoku ; options
      --player (+ --samples), --focus / --focus-color, --events-map ;
    - kkml_clean : normalisation d'un fichier KKML (mode test -n ou
      écriture en place / vers -o).

Chaque onglet construit sa ligne de commande en sous-processus, avec le
journal en direct (commun, en bas de la fenêtre).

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

ICI = os.path.dirname(os.path.abspath(__file__))

SCRIPTS_EMBEDDED = {}   # rempli par build_portable.py (version portable)
_DIR_SCRIPTS = None

LAYOUTS = ["vertical", "horizontal", "nomura", "chindami", "tuto", "mega"]
KINSOKU = ["simple", "strict", "off"]
AUTO_LAYOUT = "auto (@layout du fichier)"
AUTO_KINSOKU = "auto (@kinsoku du fichier)"


def repertoire_scripts():
    """Répertoire contenant les scripts appelés en sous-processus.
    Version portable (SCRIPTS_EMBEDDED non vide) : les scripts embarqués sont
    écrits dans %TEMP%\\kunkunshi_tools_<pid>\\ et le répertoire est supprimé
    à la fermeture (atexit)."""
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


def construire_commande(entree, sortie=None, layout=None, cols=None, kinsoku=None,
                        focus=None, focus_color=None, events_map=None,
                        player=False, samples=None, scripts_dir=None):
    """Construit la ligne de commande kkml2svg.py (onglet kkml2svg).

    entree : fichier .kkml ; sortie : -o (None = nom dérivé de l'entrée) ;
    layout : un de LAYOUTS (None = @layout du fichier) ; cols : -c (None =
    défaut) ; kinsoku : un de KINSOKU (None = @kinsoku du fichier) ; focus :
    -F (layout tuto) ; focus_color : --focus-color ; events_map :
    --events-map ; player : --player ; samples : --samples DIR ; scripts_dir :
    répertoire des scripts (défaut : repertoire_scripts())."""
    if scripts_dir is None:
        scripts_dir = repertoire_scripts()
    cmd = [sys.executable, os.path.join(scripts_dir, "kkml2svg.py"), entree]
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


def construire_commande_clean(entree, sortie=None, dry_run=False, scripts_dir=None):
    """Construit la ligne de commande kkml_clean.py (onglet kkml_clean).

    entree : fichier .kkml ; sortie : -o (None = stdout avec -n, ou
    écrasement en place sans -n) ; dry_run : -n."""
    if scripts_dir is None:
        scripts_dir = repertoire_scripts()
    cmd = [sys.executable, os.path.join(scripts_dir, "kkml_clean.py"), entree]
    if dry_run:
        cmd.append("-n")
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

        def valeurs(self):
            """-> dict des options, ou None après message d'erreur."""
            entree = self.var_entree.get().strip()
            if not entree or not os.path.isfile(entree):
                messagebox.showerror("Erreur", "Choisissez d'abord un fichier .kkml valide.")
                return None
            cols = self.var_cols.get().strip()
            if cols:
                try:
                    cols = int(cols)
                except ValueError:
                    messagebox.showerror("Erreur", "Cellules par dan : un entier, par ex. 8.")
                    return None
                if cols <= 0:
                    messagebox.showerror("Erreur", "Cellules par dan : un entier positif.")
                    return None
            else:
                cols = None
            layout = self.var_layout.get()
            if layout == AUTO_LAYOUT:
                layout = None
            kinsoku = self.var_kinsoku.get()
            if kinsoku == AUTO_KINSOKU:
                kinsoku = None
            return dict(
                entree=entree,
                sortie=self.var_sortie.get().strip() or None,
                layout=layout, cols=cols, kinsoku=kinsoku,
                focus=self.var_focus.get().strip() or None,
                focus_color=self.var_focus_color.get().strip() or None,
                events_map=self.var_events.get().strip() or None,
                player=self.var_player.get(),
                samples=self.var_samples.get().strip() or None,
            )

        def commande(self):
            valeurs = self.valeurs()
            if valeurs is None:
                return None
            return construire_commande(**valeurs)

    class OngletClean(ttk.Frame):
        """Onglet kkml_clean : entrée .kkml, sortie facultative, -n."""

        def __init__(self, parent):
            super().__init__(parent, padding=8)
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_dry = tk.BooleanVar(value=False)
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}

            ttk.Label(self, text="Fichier .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_entree, width=52).grid(row=0, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_entree).grid(row=0, column=2, **pad)

            ttk.Label(self, text="Sortie (-o) :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(self, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Button(self, text="Parcourir...", command=self._choisir_sortie).grid(row=1, column=2, **pad)
            ttk.Label(self, text="vide = -n vers stdout, ou écrasement en place sans -n",
                      foreground="gray").grid(row=2, column=1, sticky="w")

            ttk.Checkbutton(self, text="-n / --dry-run (mode test, sans écraser l'original)",
                            variable=self.var_dry).grid(row=3, column=1, sticky="w", **pad)

            self.columnconfigure(1, weight=1)

        def _choisir_entree(self):
            chemin = filedialog.askopenfilename(
                title="Fichier KKML à nettoyer",
                filetypes=[("KKML", "*.kkml"), ("Tous", "*.*")])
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
            return construire_commande_clean(
                entree, sortie=self.var_sortie.get().strip() or None,
                dry_run=self.var_dry.get())

    class KkmlGui(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("kunkunshi_tools")
            self.notebook = ttk.Notebook(self)
            self.notebook.pack(fill="both", expand=True, padx=4, pady=4)
            self.notebook.add(OngletKkml2svg(self.notebook), text="kkml2svg")
            self.notebook.add(OngletClean(self.notebook), text="kkml_clean")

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
    app.mainloop()


if __name__ == "__main__":
    main()
