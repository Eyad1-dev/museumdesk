"""The original query library and the monthly ticket sales report."""
import csv
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog

from connection import ROOT
from sales_report import period_name, totals, write_sales_pdf
from ui import Grid, frame, panel, label, field, button, MUTED, INK, TEAL, DARK, WHITE, MINT, PAPER


def empty(box):
    for widget in box.winfo_children():
        widget.destroy()


def destination(name, extension):
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    return filedialog.asksaveasfilename(initialdir=str(folder), initialfile=f"{name}.{extension}",
                                        defaultextension="." + extension,
                                        filetypes=[(extension.upper() + " files", "*."+extension)])


class Queries:
    def __init__(self, app):
        self.app, self.db = app, app.db
        app.header("SQL queries", "Choose a question to run its query from 03_SQL_Queries.sql.", self.refresh)
        top = panel(app.page)
        top.pack(fill="x", pady=(0, 14))
        bar = frame(top)
        bar.pack(fill="x", padx=16, pady=(15, 9))
        self.choice = tk.StringVar()
        titles = [f"Q{i}    {q[0].split(' (')[0]}" for i, q in enumerate(self.db.queries, 1)]
        self.selector = field(bar, self.choice, titles, width=26)
        self.selector.pack(side="left", fill="x", expand=True)
        self.selector.current(0)
        self.selector.bind("<<ComboboxSelected>>", self.refresh)
        button(bar, "View SQL", self.view).pack(side="left", padx=(10, 0))
        self.info = label(top, size=14, color=MUTED, wraplength=650)
        self.info.pack(fill="x", padx=17, pady=(0, 16))
        top.bind("<Configure>", lambda event: self.info.config(wraplength=max(200, event.width-40)))
        bottom = panel(app.page)
        bottom.pack(fill="both", expand=True)
        line = frame(bottom)
        line.pack(fill="x", padx=16, pady=11)
        self.count = label(line, size=16, bold=True)
        self.count.pack(side="left")
        self.csv = button(line, "Export CSV", self.export)
        self.csv.pack(side="right")
        self.results = frame(bottom)
        self.results.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self, *_):
        index = self.selector.current()
        self.csv.config(state="disabled")
        self.info.config(text=self.db.queries[index][2])
        empty(self.results)
        self.count.config(text="Loading results")
        self.columns, self.rows = self.db.run_query(index)
        self.count.config(text=f"Q{index+1}    /    {len(self.rows)} " + ("row" if len(self.rows)==1 else "rows"))
        self.grid = Grid(self.results, [s.replace("_", " ") for s in self.columns])
        self.grid.show(self.rows)
        self.csv.config(state="normal")
        self.app.info(f"Query {index+1} ran successfully on MuseumDB.")

    def view(self):
        i = self.selector.current()
        window = tk.Toplevel(self.app)
        window.title(f"Query {i+1}   /   03_SQL_Queries.sql")
        window.configure(bg=PAPER)
        window.geometry("790x510")
        window.transient(self.app)
        label(window, self.db.queries[i][0], 16, bold=True, wraplength=720).pack(anchor="w", padx=20, pady=15)
        code = tk.Text(window, font=("Consolas", -15), bg=DARK, fg=WHITE, padx=18, pady=16,
                       wrap="word", bd=0, selectbackground=TEAL)
        scroll = ttk.Scrollbar(window, command=code.yview)
        code.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        code.pack(fill="both", expand=True)
        code.insert("1.0", self.db.queries[i][1])
        code.config(state="disabled")
        window.bind("<Escape>", lambda _: window.destroy())

    def export(self):
        path = destination("Museum_Query_" + str(self.selector.current()+1), "csv")
        if path:
            with open(path, "w", encoding="utf-8-sig", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(self.columns)
                for row in self.rows:
                    writer.writerow("'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                                    else v for v in row)
            self.app.info(f"Saved {Path(path).name}")


class Sales:
    def __init__(self, app):
        self.app, self.db = app, app.db
        app.header("Ticket sales", "Sales by visitor category, using the purchase date recorded in Cairo.", self.refresh)
        bar = frame(app.page)
        bar.pack(fill="x", pady=(0, 15))
        label(bar, "Period", 14, MUTED, True).pack(side="left", padx=(0, 10))
        self.period = tk.StringVar()
        self.selector = field(bar, self.period, (), width=18)
        self.selector.pack(side="left")
        self.selector.bind("<<ComboboxSelected>>", self.load)
        self.pdf = button(bar, "Export PDF", self.export, "primary")
        self.pdf.pack(side="right")
        self.container = frame(app.page)
        self.container.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        self.periods = {period_name(p): p for p in self.db.months()}
        self.selector.config(values=list(self.periods))
        if self.period.get() not in self.periods:
            self.selector.current(0)
        self.load()

    def load(self, *_):
        self.pdf.config(state="disabled")
        empty(self.container)
        self.month = self.periods[self.period.get()]
        self.rows = self.db.sales(self.month)
        count, amount, mean = totals(self.rows)
        summary = frame(self.container)
        summary.pack(fill="x", pady=(0, 15))
        figures = [("Sales  (EGP)", f"{amount:,.2f}"), ("Tickets sold", f"{count:,}"),
                   ("Average price  (EGP)", f"{mean:,.2f}" if mean is not None else "N/A")]
        for i, (title, value) in enumerate(figures):
            summary.columnconfigure(i, weight=1, uniform="numbers")
            card = panel(summary) if i else frame(summary, TEAL)
            card.grid(row=0, column=i, sticky="nsew", padx=6 if i == 1 else (0, 6) if i == 0 else (6, 0))
            label(card, title, 14, MUTED if i else MINT, True).pack(anchor="w", padx=19, pady=(14, 1))
            label(card, value, 27, INK if i else WHITE, True).pack(anchor="w", padx=19, pady=(0, 15))
        label(self.container, "Includes paid and used tickets with a positive price. Excludes refunds and free tickets.",
              13, MUTED, wraplength=680).pack(side="bottom", anchor="w", pady=(12, 1))
        box = panel(self.container)
        box.pack(fill="both", expand=True)
        label(box, "Sales breakdown", 18, bold=True).pack(anchor="w", padx=18, pady=13)
        self.breakdown(box, amount)
        self.pdf.config(state="normal")
        self.app.info("Loaded ticket sales for " + self.period.get() + ".")

    def breakdown(self, box, total):
        canvas = tk.Canvas(box, height=175, width=10, bg=WHITE, highlightthickness=0)
        scroll = ttk.Scrollbar(box, command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        table = frame(box)
        item = canvas.create_window(0, 0, window=table, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(item, width=e.width))
        table.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        def line(i, name, count, sales, pct, ratio=None):
            bg = "#EAF0EC" if i == 0 else WHITE if i % 2 else "#F8FAF8"
            row = frame(table, bg)
            row.pack(fill="x")
            for index, size in enumerate((192, 105, 130, 86, 72)):
                row.columnconfigure(index, minsize=size, weight=1 if index in (0, 3) else 0)
            for j, text in [(0, name), (1, count), (2, sales), (4, pct)]:
                cell = label(row, text, 14 if i else 13, INK if i else MUTED, j == 2 or not i,
                             wraplength=170 if j == 0 else 0)
                cell.grid(row=0, column=j if i or j != 4 else 3,
                          columnspan=2 if not i and j == 4 else 1,
                          sticky="w" if j == 0 else "e", padx=16, pady=11 if i else 9)
            if ratio is not None:
                track = frame(row, "#E0EAE4", height=10)
                track.grid(row=0, column=3, sticky="ew", padx=(14, 0))
                if ratio:
                    frame(track, TEAL).place(x=0, y=0, relheight=1, relwidth=float(ratio))

        line(0, "Visitor category", "Tickets sold", "Sales (EGP)", "Share of sales")
        for i, (name, sold, value) in enumerate(self.rows, 1):
            ratio = value / total if total else 0
            line(i, name, f"{sold:,}", f"{value:,.2f}", f"{ratio:.1%}" if total else "N/A", ratio)

    def export(self):
        path = destination("Ticket_Sales_" + self.period.get().replace(" ", "_"), "pdf")
        if path:
            write_sales_pdf(path, self.month, self.rows)
            self.app.info(f"Saved {Path(path).name}")
