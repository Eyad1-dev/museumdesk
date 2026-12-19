"""Shared Tkinter layout and display helpers."""
import tkinter as tk
from tkinter import ttk
from tkinter.font import Font

INK, TEAL, DARK = "#173936", "#136758", "#113A37"
MUTED, PAPER, LINE = "#526F6B", "#F3F5F1", "#DCE4DE"
MINT, WHITE, GOLD = "#E0EEE7", "#FFFFFF", "#E5B665"
RED = "#A43C32"


def font(size=14, bold=False):
    return ("Segoe UI" + (" Semibold" if bold else ""), -size)


def frame(parent, bg=None, **kwargs):
    return tk.Frame(parent, bg=bg or parent["bg"], **kwargs)


def panel(parent):
    return frame(parent, WHITE, highlightthickness=1, highlightbackground=LINE)


def label(parent, text="", size=14, color=INK, bold=False, **kwargs):
    return tk.Label(parent, text=text, fg=color, bg=parent["bg"], font=font(size, bold),
                    bd=0, padx=0, pady=0, anchor="w", justify="left", **kwargs)


def button(parent, text, command, kind="light", **opts):
    bg, fg, hover = {
        "light": (MINT, TEAL, "#CFE4D9"), "primary": (TEAL, WHITE, DARK),
        "danger": ("#FBEAE5", RED, "#F7DCD6"), "plain": (parent["bg"], MUTED, MINT),
    }[kind]
    b = tk.Button(parent, text=text, command=command, font=font(14, True), bg=bg, fg=fg,
                  activebackground=hover, activeforeground=fg, relief="flat", bd=0,
                  padx=14, pady=8, cursor="hand2", disabledforeground="#8FA39E", **opts)
    b.bind("<Enter>", lambda e: b.configure(bg=hover))
    b.bind("<Leave>", lambda e: b.configure(bg=bg))
    return b


def field(parent, var, choices=None, width=20):
    if choices is not None:
        return ttk.Combobox(parent, textvariable=var, state="readonly", font=font(),
                            values=choices, width=width, height=12)
    return ttk.Entry(parent, textvariable=var, font=font(), width=width)


def theme(root):
    root.option_add("*TCombobox*Listbox.font", "{Segoe UI} -14")
    style = ttk.Style(root)
    style.theme_use("clam")
    for widget in ("TEntry", "TCombobox"):
        style.configure(widget, padding=(8, 7), bordercolor="#C7D4CD", lightcolor=WHITE,
                        darkcolor=WHITE, fieldbackground=WHITE, foreground=INK, arrowcolor=INK)
        style.map(widget, bordercolor=[("focus", TEAL)],
                  foreground=[("disabled", MUTED), ("readonly", INK)],
                  fieldbackground=[("disabled", PAPER), ("readonly", WHITE)],
                  selectbackground=[("readonly", WHITE)], selectforeground=[("readonly", INK)])
    style.configure("Treeview", rowheight=37, font=font(), background=WHITE,
                    foreground=INK, fieldbackground=WHITE, borderwidth=0, relief="flat")
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Treeview.Heading", background="#EAF0EC", foreground=MUTED, relief="flat",
                    padding=(9, 9), font=font(13, True), borderwidth=0)
    style.map("Treeview.Heading", background=[("active", MINT)])
    style.map("Treeview", background=[("selected", "#CEE9DE")], foreground=[("selected", DARK)])
    style.configure("TScrollbar", background="#D7E3DC", troughcolor=PAPER,
                    arrowcolor=MUTED, bordercolor=PAPER, relief="flat", arrowsize=13)


def logo(parent):
    art = tk.Canvas(parent, width=80, height=48, bg=DARK, highlightthickness=0)
    art.create_oval(45, 3, 65, 23, fill=GOLD, outline="")
    art.create_polygon(5, 41, 30, 7, 55, 41, fill="#F7E8C5", outline=DARK, width=2)
    art.create_polygon(30, 9, 37, 40, 53, 40, fill="#C68B48", outline="")
    art.create_polygon(45, 41, 60, 21, 75, 41, fill=GOLD, outline=DARK, width=2)
    art.create_line(2, 44, 78, 44, fill=GOLD, width=2)
    return art


class Grid:
    def __init__(self, parent, titles, widths=None):
        box = frame(parent)
        box.pack(fill="both", expand=True)
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.tree = t = ttk.Treeview(box, show="headings", columns=list(range(len(titles))),
                                     selectmode="browse", height=4)
        sy = ttk.Scrollbar(box, orient="vertical", command=t.yview)
        sx = ttk.Scrollbar(box, orient="horizontal", command=t.xview)
        t.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        t.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        t.tag_configure("stripe", background="#F7F9F6")
        self.widths = widths
        self.titles = titles
        for i, title in enumerate(titles):
            t.heading(i, text=title, anchor="w")
            width = widths[i] if widths else 125
            t.column(i, width=width, minwidth=width, anchor="w", stretch=not widths or i == 1)

    def show(self, rows):
        t = self.tree
        t.delete(*t.get_children())
        if not self.widths:
            measure = Font(font=font(14)).measure
            for i, title in enumerate(self.titles):
                width = max([measure(title)+34, 90] + [measure(str(r[i]))+30 for r in rows])
                t.column(i, width=width, minwidth=width)
        for n, r in enumerate(rows):
            values = ["  " + (str(v) if v is not None else "—") for v in r]
            t.insert("", "end", iid=str(n), values=values, tags=("stripe",) if n % 2 else ())
