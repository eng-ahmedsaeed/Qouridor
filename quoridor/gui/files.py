"""The system's own "open" and "save" windows, from Tkinter."""

import tkinter
from pathlib import Path
from tkinter import filedialog

FOLDER = Path("saves")
OPTIONS = {"filetypes": [("Quoridor game", "*.json")], "initialdir": str(FOLDER)}


def _ask(dialog, **extra) -> str:
    FOLDER.mkdir(exist_ok=True)
    root = tkinter.Tk()
    root.withdraw()                         # only the dialog is wanted
    root.attributes("-topmost", True)
    try:
        return dialog(parent=root, **OPTIONS, **extra) or ""
    finally:
        root.destroy()


def ask_save_path() -> str:
    """The chosen file, or an empty string if the user cancelled."""
    return _ask(filedialog.asksaveasfilename, defaultextension=".json",
                initialfile="game.json")


def ask_open_path() -> str:
    return _ask(filedialog.askopenfilename)
