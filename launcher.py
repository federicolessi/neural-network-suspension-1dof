import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import yaml
import os
import sys
import threading
from datetime import datetime
import platform

# === Funzione per leggere il file YAML ===
def load_config(path="config.yaml"):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

class ScriptLauncher(tk.Tk):

    def __init__(self, config_path="config.yaml"):
        super().__init__()
        self.title("Lancia Script Python")
        self.geometry("950x750")

        self.config_path = config_path
        self.config = load_config(config_path)

        self.params_entries = {}
        self.process = None
        self.running = False

        self.create_widgets()

    # ---------------------------------------------------------
    #                       GUI
    # ---------------------------------------------------------
    def create_widgets(self):

        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        topbar = ttk.Frame(main_frame)
        topbar.pack(fill="x")

        # === Spia stato script ===
        self.status_light = tk.Canvas(topbar, width=20, height=20, highlightthickness=0)
        self.status_light.pack(side="left", padx=(0, 10))
        self.set_status_light(False)

        # === Label "script" ===
        ttk.Label(topbar, text="Seleziona uno script:",
                  font=("Segoe UI", 11, "bold")).pack(side="left")

        # === Combo script ===
        self.script_var = tk.StringVar()
        script_names = list(self.config.get("scripts", {}).keys())
        self.script_combo = ttk.Combobox(
            topbar, textvariable=self.script_var, values=script_names,
            state="readonly", width=60
        )
        self.script_combo.pack(side="left", padx=(10, 10))
        self.script_combo.bind("<<ComboboxSelected>>", self.show_script_params)

        # === Pulsante reload YAML ===
        ttk.Button(topbar, text="Ricarica YAML", command=self.reload_yaml)\
            .pack(side="left", padx=10)

        # ---- PARAMETRI ----
        self.params_frame = ttk.Frame(main_frame)
        self.params_frame.pack(fill="x", pady=15)

        # ---- BOTTONI ----
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=10)

        ttk.Button(button_frame, text="Esegui Script", command=self.run_script)\
            .pack(side="left", padx=5)

        ttk.Button(button_frame, text="Interrompi Script", command=self.stop_script)\
            .pack(side="left", padx=5)

        ttk.Button(button_frame, text="Apri cartella log", command=self.open_log_folder)\
            .pack(side="left", padx=5)

        # ---- LOG LIVE ----
        ttk.Label(main_frame, text="Output script:",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(20, 5))

        log_frame = ttk.Frame(main_frame)
        log_frame.pack(fill="both", expand=True)

        self.log_text = tk.Text(
            log_frame, height=22, state="disabled",
            wrap="word", bg="#f2f2f2"
        )
        self.log_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

    # ---------------------------------------------------------
    #                     STATO (SPIA)
    # ---------------------------------------------------------
    def set_status_light(self, running: bool):
        """Imposta la spia rossa o verde."""
        self.running = running
        self.status_light.delete("all")
        color = "red" if running else "green"
        self.status_light.create_oval(3, 3, 17, 17, fill=color)

    # ---------------------------------------------------------
    #                     YAML RELOAD
    # ---------------------------------------------------------
    def reload_yaml(self):
        try:
            self.config = load_config(self.config_path)
            script_names = list(self.config.get("scripts", {}).keys())
            self.script_combo["values"] = script_names
            self.script_combo.set("")
            self.clear_params()
            self.append_log("\n[YAML ricaricato]\n")
        except Exception as e:
            messagebox.showerror("Errore", f"Errore ricaricando YAML:\n{e}")

    # ---------------------------------------------------------
    #                        PARAMETRI
    # ---------------------------------------------------------
    def clear_params(self):
        for w in self.params_frame.winfo_children():
            w.destroy()
        self.params_entries.clear()

    def show_script_params(self, event=None):
        self.clear_params()

        script_name = self.script_var.get()
        info = self.config["scripts"].get(script_name, {})
        params = info.get("params", {})

        desc = info.get("description", "")
        if desc:
            ttk.Label(self.params_frame, text=desc,
                      wraplength=850, font=("Segoe UI", 9, "italic"))\
                .pack(anchor="w", pady=5)

        for pname, pinfo in params.items():
            row = ttk.Frame(self.params_frame)
            row.pack(fill="x", pady=3)

            ttk.Label(row, text=pinfo.get("label", pname) + ":")\
                .pack(side="left", padx=5)

            default = str(pinfo.get("default", ""))
            var = tk.StringVar(value=default)

            entry = ttk.Entry(row, textvariable=var, width=60)
            entry.pack(side="left", padx=5)

            if default == "@browse@":
                def browse(v=var):
                    f = filedialog.askopenfilename(initialdir=os.getcwd())
                    if f:
                        v.set(f)
                ttk.Button(row, text="Sfoglia", command=browse).pack(side="left", padx=5)

            self.params_entries[pname] = var

    # ---------------------------------------------------------
    #                         LOG
    # ---------------------------------------------------------
    def append_log(self, text):
        self.log_text.config(state="normal")
        self.log_text.insert("end", text)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    # ---------------------------------------------------------
    #                      ESECUZIONE
    # ---------------------------------------------------------
    def run_script(self):

        if self.running:
            messagebox.showwarning("Attenzione", "Uno script è già in esecuzione.")
            return

        script_name = self.script_var.get()
        if not script_name:
            messagebox.showwarning("Attenzione", "Seleziona uno script.")
            return

        script_path = os.path.abspath(script_name)
        if not os.path.exists(script_path):
            messagebox.showerror("Errore", f"Lo script '{script_name}' non esiste.")
            return

        # --- Prepara comando ---
        args = [sys.executable, script_path]
        for name, var in self.params_entries.items():
            args.append(f"--{name}")
            args.append(str(var.get()))

        # --- Log file ---
        os.makedirs("logs", exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_path = os.path.join("logs", f"{timestamp}_{script_name}.log")

        # --- Reset log ---
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

        # --- Riga comando nel log ---
        cmdline = " ".join(args)
        heading = (
            "\n=== Comando eseguito ===\n"
            + cmdline +
            "\n=========================\n\n"
        )
        self.append_log(heading)

        # --- Avvio thread ---
        thread = threading.Thread(
            target=self._execute_and_stream,
            args=(args, cmdline, log_path),
            daemon=True
        )
        thread.start()

        self.set_status_light(True)

    def _execute_and_stream(self, args, cmdline, logfile_path):
        """Esegue lo script e aggiorna il log in tempo reale."""
        try:
            with open(logfile_path, "w", encoding="utf-8") as file:

                file.write("=== Comando eseguito ===\n")
                file.write(cmdline + "\n")
                file.write("=========================\n\n")

                self.process = subprocess.Popen(
                    args,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1
                )

                for line in self.process.stdout:
                    file.write(line)
                    self.append_log(line)

                self.process.wait()
                file.write(f"\n--- Script terminato (code {self.process.returncode}) ---\n")

                self.append_log(f"\n--- Script terminato (code {self.process.returncode}) ---\n")

        except Exception as e:
            self.append_log(f"[ERRORE] {e}\n")

        finally:
            self.set_status_light(False)
            self.process = None

    # ---------------------------------------------------------
    #                     STOP SCRIPT
    # ---------------------------------------------------------
    def stop_script(self):
        if self.process and self.running:
            try:
                self.process.terminate()
                self.append_log("\n[Processo interrotto dall’utente]\n")
            except Exception as e:
                self.append_log(f"\n[Errore nell'interruzione: {e}]\n")
        self.set_status_light(False)

    # ---------------------------------------------------------
    #                 APRI CARTELLA LOG
    # ---------------------------------------------------------
    def open_log_folder(self):
        logdir = os.path.abspath("logs")
        os.makedirs(logdir, exist_ok=True)

        if platform.system() == "Windows":
            os.startfile(logdir)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", logdir])
        else:
            subprocess.Popen(["xdg-open", logdir])


if __name__ == "__main__":
    app = ScriptLauncher("config.yaml")
    app.mainloop()
