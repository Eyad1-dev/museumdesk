"""Two editable directories backed by dbo.Visitor and dbo.Membership."""
from datetime import date
import tkinter as tk
from tkinter import messagebox

from database import STATUSES, next_id
from ui import Grid, frame, panel, label, field, button, MUTED, TEAL, LINE


class Directory:
    def __init__(self, app, members=False):
        self.app, self.db, self.members = app, app.db, members
        self.word = "membership" if members else "visitor"
        self.rows, self.shown, self.editing = [], [], None
        self.visitor_keys = {}
        self.search, self.key, self.person, self.detail, self.status = [tk.StringVar() for _ in range(5)]
        app.header("Memberships" if members else "Visitors",
                   "Select a row to update it, or use the form to add a new record.", self.refresh)
        body = frame(app.page)
        body.pack(fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        box = panel(body)
        box.grid(row=0, column=0, sticky="nsew")
        editor = panel(body)
        editor.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        editor.columnconfigure(0, minsize=289, weight=1)
        card = frame(editor)
        card.grid(row=0, column=0, sticky="ew", padx=19, pady=12)
        self.title = label(card, size=20, bold=True)
        self.title.pack(fill="x", pady=(0, 5))
        self.id_input = self.input(card, self.word.capitalize() + " ID", self.key)
        if members:
            self.person_input = self.input(card, "Visitor ID and name", self.person, ())
            self.input(card, "Start date  (YYYY-MM-DD)", self.detail)
            self.input(card, "Status", self.status, STATUSES)
        else:
            self.person_input = self.input(card, "Full name", self.person)
            self.input(card, "Phone  (optional)", self.detail)
        self.save_button = button(card, "", self.save, "primary")
        self.save_button.pack(fill="x", pady=(14, 8))
        options = frame(card)
        options.pack(fill="x")
        self.reset_button = button(options, "New", self.clear)
        self.reset_button.pack(side="left", fill="x", expand=True)
        self.delete_button = button(options, "Delete", self.delete, "danger")
        self.delete_button.pack(side="right", fill="x", expand=True, padx=(8, 0))
        frame(card, LINE, height=1).pack(fill="x", pady=(12, 8))
        self.hint = label(card, size=13, color=MUTED, wraplength=247)
        self.hint.pack(fill="x")

        bar = frame(box)
        bar.pack(fill="x", padx=16, pady=13)
        label(bar, "Search", 14, MUTED, True).pack(side="left", padx=(0, 10))
        self.search_box = field(bar, self.search, width=10)
        self.search_box.pack(side="left", fill="x", expand=True)
        button(bar, "Clear", lambda: self.search.set(""), "plain").pack(side="left", padx=(4, 0))
        self.counter = label(box, size=13, color=TEAL, bold=True)
        self.counter.pack(side="bottom", anchor="w", padx=16, pady=11)
        if members:
            self.grid = Grid(box, ["ID", "Visitor name", "Visitor ID", "Start date", "Status"],
                             [52, 146, 88, 110, 102])
        else:
            self.grid = Grid(box, ["Visitor ID", "Full name", "Phone"], [93, 155, 150])
        self.grid.tree.bind("<<TreeviewSelect>>", self.pick)
        self.search.trace_add("write", self.filter_rows)
        self.refresh()

    def input(self, parent, caption, var, choices=None):
        label(parent, caption, 13, MUTED, True).pack(anchor="w", pady=(8, 3))
        widget = field(parent, var, choices, width=18)
        widget.pack(fill="x")
        return widget

    def refresh(self, focus_key=None):
        people = self.db.visitors()
        self.rows = self.db.memberships() if self.members else people
        if self.members:
            taken = {row[2] for row in self.rows}
            self.visitor_keys = {f"{key}   {name}": key for key, name, _ in people if key not in taken}
        self.filter_rows()
        if focus_key is not None:
            for index, row in enumerate(self.shown):
                if row[0] == focus_key:
                    t = self.grid.tree
                    t.selection_set(str(index))
                    t.focus(str(index))
                    t.see(str(index))
                    self.pick()
                    break
        self.app.info("Loaded from MuseumDB")

    def filter_rows(self, *_):
        match = self.search.get().strip().casefold()
        self.shown = [row for row in self.rows if not match or any(
            match in str(v).casefold() for v in row if v is not None)]
        self.grid.show(self.shown)
        total = len(self.rows)
        self.counter.config(text=(f"Showing {len(self.shown)} of {total} {self.word}s"
                                  if self.shown else "No matching records"))
        self.clear()

    def clear(self):
        self.editing = None
        t = self.grid.tree
        t.selection_remove(*t.selection())
        self.title.config(text="New " + self.word)
        self.id_input.config(state="normal")
        self.key.set(str(next_id(self.rows)))
        self.person.set("")
        self.detail.set(date.today().isoformat() if self.members else "")
        self.status.set("Active")
        self.delete_button.config(state="disabled")
        self.save_button.config(text="Add " + self.word, state="normal")
        if self.members:
            self.person_input.config(state="readonly", values=list(self.visitor_keys))
            note = "Only visitors without memberships appear here."
            if not self.visitor_keys:
                self.save_button.config(state="disabled")
                note = "Add a visitor first. All current visitors have memberships."
        else:
            note = "The suggested ID is the next number in the visitor list."
        self.hint.config(text=note)

    def pick(self, *_):
        selection = self.grid.tree.selection()
        if not selection:
            return
        row = self.shown[int(selection[0])]
        self.editing = row
        self.key.set(str(row[0]))
        self.id_input.config(state="disabled")
        self.title.config(text="Edit " + self.word)
        if self.members:
            self.person_input.config(state="disabled")
            self.person.set(f"{row[2]}   {row[1]}")
            self.detail.set(row[3])
            self.status.set(row[4])
            self.hint.config(text="Choose New to enrol another visitor.")
        else:
            self.person.set(row[1])
            self.detail.set(row[2] or "")
            self.hint.config(text="Choose New to clear the form and add another visitor.")
        self.save_button.config(text="Save changes", state="normal")
        self.delete_button.config(state="normal")

    def save(self):
        edit = self.editing is not None
        key = self.editing[0] if edit else self.key.get()
        if self.members:
            visitor = self.editing[2] if edit else self.visitor_keys.get(self.person.get())
            if visitor is None:
                raise ValueError("Choose a visitor from the list.")
            self.db.save_membership(key, visitor, self.detail.get().strip(), self.status.get(), edit=edit)
        else:
            self.db.save_visitor(key, self.person.get(), self.detail.get(), edit=edit)
        self.search.set("")
        self.refresh(int(key))
        self.app.info(f"{self.word.capitalize()} {key} " + ("updated." if edit else "added."))

    def delete(self):
        if not self.editing:
            return
        key, name = self.editing[:2]
        if not messagebox.askyesno("Confirm deletion",
                f"Delete {self.word} {key} for {name}?\n\nThis permanently removes this record.",
                icon="warning", default="no", parent=self.app):
            return
        if self.members:
            self.db.delete_membership(key)
        else:
            self.db.delete_visitor(key)
        self.refresh()
        self.app.info(f"{self.word.capitalize()} {key} deleted.")
