#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kkml_gui.py — Interface graphique (tkinter, bibliothèque standard) pour
piloter kkml2svg.py sans ligne de commande.

Fonctionnalités :
    - sélection d'un fichier .kkml source et d'une destination ;
    - choix du layout, du nombre de cellules par dan, du kinsoku ;
    - options avancées de kkml2svg : --player (+ --samples), --focus /
      --focus-color, --events-map ;
    - exécution de kkml2svg.py en sous-processus, avec le journal en direct.

Usage :
    python3 kkml_gui.py

Dépendance : tkinter (inclus avec Python, avec interface graphique).
La fonction construire_commande est utilisable hors interface, sans tkinter.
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


def repertoire_scripts():
    """Répertoire contenant le script kkml2svg.py appelé en sous-processus.
    Version portable (SCRIPTS_EMBEDDED non vide) : le script embarqué est
    écrit dans %TEMP%\\kunkunshi_tools_<pid>\\ et le répertoire est supprimé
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


def construire_commande(entree, sortie=None, layout=None, cols=None, kinsoku=None,
                        focus=None, focus_color=None, events_map=None,
                        player=False, samples=None, scripts_dir=None):
    """Construit la ligne de commande kkml2svg.py.

    entree : fichier .kkml ; sortie : -o (None = nom dérivé de l'entrée) ;
    layout : un de LAYOUTS (None = @layout du fichier) ; cols : -c (None =
    défaut) ; kinsoku : un de KINSOKU (None = @kinsoku du fichier) ; focus :
    -F (layout tuto) ; focus_color : --focus-color ; events_map :
    --events-map ; player : --player ; samples : --samples DIR ; scripts_dir :
    répertoire de kkml2svg.py (défaut : repertoire_scripts())."""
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


def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext

    class KkmlGui(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("kunkunshi_tools — kkml2svg")
            self.var_entree = tk.StringVar()
            self.var_sortie = tk.StringVar()
            self.var_layout = tk.StringVar(value="")
            self.var_cols = tk.StringVar()
            self.var_kinsoku = tk.StringVar(value="")
            self.var_player = tk.BooleanVar(value=False)
            self.var_samples = tk.StringVar()
            self.var_focus = tk.StringVar()
            self.var_focus_color = tk.StringVar()
            self.var_events = tk.StringVar()
            self._layout_avant_player = None
            self._construire()

        def _construire(self):
            pad = {"padx": 6, "pady": 3}
            cadre = ttk.Frame(self, padding=8)
            cadre.pack(fill="both", expand=True)

            ttk.Label(cadre, text="Fichier .kkml :").grid(row=0, column=0, sticky="w", **pad)
            ttk.Entry(cadre, textvariable=self.var_entree, width=52).grid(row=0, column=1, **pad)
            ttk.Button(cadre, text="Parcourir...", command=self._choisir_entree).grid(row=0, column=2, **pad)

            ttk.Label(cadre, text="Sortie :").grid(row=1, column=0, sticky="w", **pad)
            ttk.Entry(cadre, textvariable=self.var_sortie, width=52).grid(row=1, column=1, **pad)
            ttk.Button(cadre, text="Parcourir...", command=self._choisir_sortie).grid(row=1, column=2, **pad)
            ttk.Label(cadre, text="vide = nom dérivé de l'entrée (.svg, ou -player.html avec --player)",
                      foreground="gray").grid(row=2, column=1, sticky="w")

            ttk.Label(cadre, text="Layout :").grid(row=3, column=0, sticky="w", **pad)
            self.combo_layout = ttk.Combobox(cadre, textvariable=self.var_layout, state="readonly",
                                             values=[AUTO_LAYOUT] + LAYOUTS, width=24)
            self.combo_layout.current(0)
            self.combo_layout.grid(row=3, column=1, sticky="w", **pad)

            ttk.Label(cadre, text="Cellules par dan (-c) :").grid(row=4, column=0, sticky="w", **pad)
            ttk.Entry(cadre, textvariable=self.var_cols, width=8).grid(row=4, column=1, sticky="w", **pad)

            ttk.Label(cadre, text="Kinsoku :").grid(row=5, column=0, sticky="w", **pad)
            combo = ttk.Combobox(cadre, textvariable=self.var_kinsoku, state="readonly",
                                 values=["auto (@kinsoku du fichier)"] + KINSOKU, width=24)
            combo.current(0)
            combo.grid(row=5, column=1, sticky="w", **pad)

            ttk.Checkbutton(cadre, text="--player (lecteur HTML, layout tuto)",
                            variable=self.var_player).grid(row=6, column=1, sticky="w", **pad)
            self.var_player.trace_add("write", self._on_player)

            ttk.Label(cadre, text="--samples DIR :").grid(row=7, column=0, sticky="w", **pad)
            ttk.Entry(cadre, textvariable=self.var_samples, width=52).grid(row=7, column=1, **pad)
            ttk.Button(cadre, text="Parcourir...", command=self._choisir_samples).grid(row=7, column=2, **pad)

            ttk.Label(cadre, text="--focus (-F, tuto) :").grid(row=8, column=0, sticky="w", **pad)
            ttk.Entry(cadre, textvariable=self.var_focus, width=20).grid(row=8, column=1, sticky="w", **pad)
            ttk.Label(cadre, text="couleur :").grid(row=8, column=1, sticky="e", padx=(200, 0))
            ttk.Entry(cadre, textvariable=self.var_focus_color, width=12).grid(row=8, column=2, sticky="w", **pad)

            ttk.Label(cadre, text="--events-map :").grid(row=9, column=0, sticky="w", **pad)
            ttk.Entry(cadre, textvariable=self.var_events, width=52).grid(row=9, column=1, **pad)
            ttk.Button(cadre, text="Parcourir...", command=self._choisir_events).grid(row=9, column=2, **pad)

            self.bouton_lancer = ttk.Button(cadre, text="Lancer kkml2svg", command=self._lancer)
            self.bouton_lancer.grid(row=10, column=1, sticky="w", pady=(8, 3))

            self.journal = scrolledtext.ScrolledText(cadre, width=80, height=16, state="disabled")
            self.journal.grid(row=11, column=0, columnspan=3, sticky="nsew", **pad)
            cadre.rowconfigure(11, weight=1)
            cadre.columnconfigure(1, weight=1)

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

        def _ecrire_log(self, texte):
            self.journal.config(state="normal")
            self.journal.insert("end", texte)
            self.journal.see("end")
            self.journal.config(state="disabled")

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

        def _valeurs(self):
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
            if kinsoku.startswith("auto"):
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

        def _lancer(self):
            valeurs = self._valeurs()
            if valeurs is None:
                return
            commande = construire_commande(**valeurs)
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
                messagebox.showinfo("Terminé", "kkml2svg a terminé sans erreur.")
            else:
                self._ecrire_log(f"\nÉchec (code {code}).\n")
                messagebox.showerror("Échec",
                                     f"kkml2svg a échoué (code {code}). Consultez le journal.")

    app = KkmlGui()
    app.mainloop()


if __name__ == "__main__":
    main()
