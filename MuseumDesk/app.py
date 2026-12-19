"""Run this file to open the Giza Plateau National Museum staff application."""
import tkinter as tk
from tkinter import messagebox
import traceback
import pyodbc

from connection import configured_server
from database import Museum
from insights import Queries, Sales
from records import Directory
from ui import theme, frame, label, button, logo, font, DARK, MUTED, GOLD, WHITE, PAPER, RED, TEAL


class MuseumApp(tk.Tk):
    def __init__(self, db=None):
        super().__init__()
        self.title("Giza Plateau National Museum   /   Visitor services")
        width, height = min(1210, self.winfo_screenwidth()-40), min(765, self.winfo_screenheight()-96)
        self.geometry(f"{width}x{height}")
        self.minsize(940, 640)
        self.configure(bg=PAPER)
        theme(self)
        self.db = db
        self.active = 0
        self.nav = []
        side = frame(self, DARK, width=214)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        logo(side).pack(anchor="w", padx=20, pady=(26, 10))
        label(side, "Giza Plateau\nNational Museum", 20, WHITE, True).pack(anchor="w", padx=24)
        label(side, "VISITOR SERVICES", 11, GOLD, True).pack(anchor="w", padx=24, pady=(9, 24))
        frame(side, "#345B55", height=1).pack(fill="x", padx=22, pady=(0, 20))
        for i, name in enumerate(["Visitors", "Memberships", "SQL queries", "Ticket sales"]):
            if i == 2:
                label(side, "REPORTS", 11, "#A9C5BD", True).pack(anchor="w", padx=24, pady=(25, 8))
            btn = tk.Button(side, text=name, anchor="w", command=lambda index=i: self.open_page(index),
                            font=font(16, True), fg=WHITE, bg=DARK, activebackground=TEAL,
                            activeforeground=WHITE, relief="flat", bd=0, padx=14, pady=11, cursor="hand2")
            btn.pack(fill="x", padx=11, pady=2)
            self.nav.append(btn)
        footer = frame(side)
        footer.pack(side="bottom", fill="x", padx=23, pady=24)
        self.online = label(footer, "Connecting...", 14, GOLD, True)
        self.online.pack(anchor="w")
        self.endpoint = label(footer, size=12, color="#C6DCD5", wraplength=168)
        self.endpoint.pack(anchor="w", pady=(4, 0))
        main = frame(self)
        main.pack(fill="both", expand=True, padx=25, pady=(22, 14))
        bar = frame(main)
        bar.pack(side="bottom", fill="x", pady=(12, 0))
        label(bar, "TEAM 23", 11, MUTED, True).pack(side="right", padx=(8, 0))
        self.notice = label(bar, size=13, color=TEAL)
        self.notice.pack(side="left", fill="x", expand=True)
        self.page = frame(main)
        self.page.pack(fill="both", expand=True)
        self.connect()

    def connect(self):
        try:
            self.db = self.db or Museum()
            self.db.server.check()
            self.online.config(text="●  MuseumDB", fg="#A7E7BE")
            self.endpoint.config(text=self.db.server.name)
            self.open_page(self.active)
        except (RuntimeError, ValueError, OSError, pyodbc.Error) as exc:
            self.failed(exc)

    def failed(self, exc):
        self.online.config(text="●  Disconnected", fg=GOLD)
        self.endpoint.config(text=configured_server())
        self.db = None
        self.clear()
        label(self.page, "Connection unavailable", 28, bold=True).pack(anchor="w", pady=(18, 10))
        label(self.page, "Check that SQL Server is running, MuseumDB exists and server.txt matches your "
              "instance. Then retry the connection.", 16, MUTED, wraplength=565).pack(anchor="w")
        button(self.page, "Retry connection", self.connect, "primary").pack(anchor="w", pady=20)
        label(self.page, str(exc), 13, MUTED, wraplength=610).pack(anchor="w")
        self.info("Unable to read MuseumDB.", True)

    def info(self, text, error=False):
        self.notice.config(text=text, fg=RED if error else TEAL)

    def clear(self):
        for w in self.page.winfo_children():
            w.destroy()

    def header(self, title, subtitle, refresh):
        line = frame(self.page)
        line.pack(fill="x", pady=(0, 17))
        button(line, "Refresh", refresh).pack(side="right", padx=(8, 0))
        label(line, title, 31, bold=True).pack(anchor="w")
        label(line, subtitle, 14, MUTED).pack(anchor="w", pady=(3, 0))

    def open_page(self, index):
        self.active = index
        if not self.db:
            return self.connect()
        for i, btn in enumerate(self.nav):
            btn.config(bg=TEAL if i == index else DARK, fg=WHITE if i == index else "#CCE1D9")
        self.clear()
        if index < 2:
            self.screen = Directory(self, members=index == 1)
        elif index == 2:
            self.screen = Queries(self)
        else:
            self.screen = Sales(self)

    def report_callback_exception(self, kind, exc, tb):
        # All button and selection handlers use this shared error path.
        if isinstance(exc, pyodbc.Error) and exc.args and str(exc.args[0]).startswith(("08", "IM", "HYT")):
            self.failed(exc)
            return
        if not isinstance(exc, (ValueError, OSError, pyodbc.Error)):
            traceback.print_exception(kind, exc, tb)
        self.info("Check the message and try again.", True)
        messagebox.showerror("MuseumDB", str(exc), parent=self)


if __name__ == "__main__":
    MuseumApp().mainloop()
