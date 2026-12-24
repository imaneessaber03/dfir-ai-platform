"""Double-click entry point after local dependency setup."""
import os
import socket
import subprocess
import sys
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

base=Path(__file__).resolve().parent
os.chdir(base)
ui=tk.Tk()
ui.withdraw()
try:
    with socket.socket() as probe:
        running=probe.connect_ex(("127.0.0.1",8765))==0
    if not running:
        python=base/".venv"/"Scripts"/"pythonw.exe"
        if not python.exists():
            raise RuntimeError("Install the collector environment first. See docs/acquisition.md.")
        root=filedialog.askdirectory(title="Select the read-only evidence directory")
        if not root:
            sys.exit()
        os.environ["DFIR_IMAGES"]=root
        (base/"data").mkdir(exist_ok=True)
        with (base/"data"/"collector.log").open("a") as log:
            child=subprocess.Popen([str(python),"-m","uvicorn","backend.collector:app","--host","127.0.0.1",
                                    "--port","8765"],stdout=log,stderr=log)
            try:
                child.wait(timeout=3)
                raise RuntimeError("Collector did not start. See data/collector.log.")
            except subprocess.TimeoutExpired:
                pass
    webbrowser.open("http://127.0.0.1:8000/")
except Exception as exc:
    messagebox.showerror("Acquisition collector",str(exc))
