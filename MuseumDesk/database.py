"""All the SQL used by the staff screens. Values are bound separately with ?."""
from contextlib import closing
from datetime import date
from decimal import Decimal
import re
import pyodbc

from connection import ROOT, Server

STATUSES = ("Active", "Inactive", "Expired", "Cancelled", "Suspended")
ALL = "All dates"

# Read the team's eight SELECT statements, including their original explanations.
def query_library():
    script = (ROOT / "sql" / "03_SQL_Queries.sql").read_text(encoding="utf-8-sig")
    queries = []
    for block in re.split(r"(?m)^-- Q\d+\. ", script)[1:]:
        title, body = block.strip().split("\n", 1)
        sql, note = body.split("-- Explanation", 1)
        queries.append((title, sql.strip(), " ".join(
            line.removeprefix("-- ").strip() for line in note.strip().splitlines())))
    if len(queries) != 8:
        raise ValueError("Check the original file sql/03_SQL_Queries.sql.")
    return queries


def valid_id(value):
    try:
        number = int(str(value).strip())
        if 1 <= number <= 2147483647:
            return number
    except ValueError:
        pass
    raise ValueError("Use a whole number from 1 to 2147483647 for the ID.")


def next_id(rows):
    return max((r[0] for r in rows), default=0) + 1


def text_field(value, label, limit):
    value = value.strip()
    if not value or len(value.encode("utf-16-le")) > limit * 2:
        raise ValueError(f"Enter a {label} of up to {limit} characters.")
    return value


class Museum:
    def __init__(self, server=None):
        self.server = server or Server()
        self.queries = query_library()

    def select(self, sql, params=()):
        with closing(self.server.connect()) as conn:
            cur = conn.cursor()
            cur.execute(sql, *params)
            return [c[0] for c in cur.description], [tuple(row) for row in cur.fetchall()]

    def change(self, sql, params):
        with closing(self.server.connect()) as conn:
            try:
                cur = conn.cursor()
                cur.execute(sql, *params)
                if cur.rowcount != 1:
                    raise ValueError("The record was not found. Refresh the list and try again.")
                conn.commit()
            except Exception as exc:
                conn.rollback()
                if isinstance(exc, pyodbc.Error):
                    message = str(exc)
                    if "UQ_Membership_Visitor_ID" in message:
                        raise ValueError("That visitor already has a membership. Edit it instead.") from exc
                    if "2627" in message or "2601" in message:
                        raise ValueError("This ID already exists. Refresh and use a free ID.") from exc
                    if "547" in message:
                        if sql.startswith("DELETE"):
                            raise ValueError("Linked records prevent deletion. Check tickets, memberships "
                                             "and event invitations. Nothing was deleted.") from exc
                        raise ValueError("Check the selected visitor and membership details.") from exc
                raise

    def visitors(self):
        return self.select("SELECT Visitor_ID, Name, Phone FROM dbo.Visitor ORDER BY Visitor_ID")[1]

    def memberships(self):
        return self.select("""
            SELECT m.Membership_ID, v.Name, m.Visitor_ID,
                   CONVERT(char(10), m.Start_Date, 23) AS Start_Date, m.[Status]
            FROM dbo.Membership AS m
            INNER JOIN dbo.Visitor AS v ON m.Visitor_ID = v.Visitor_ID
            ORDER BY m.Membership_ID
        """)[1]

    def save_visitor(self, visitor_id, name, phone, *, edit=False):
        key = valid_id(visitor_id)
        name = text_field(name, "name", 120)
        phone = text_field(phone, "phone number", 25) if phone.strip() else None
        if edit:
            self.change("UPDATE dbo.Visitor SET Name = ?, Phone = ? WHERE Visitor_ID = ?",
                        (name, phone, key))
        else:
            self.change("INSERT INTO dbo.Visitor (Visitor_ID, Name, Phone) VALUES (?, ?, ?)",
                        (key, name, phone))

    def save_membership(self, membership_id, visitor_id, start, status, *, edit=False):
        key, visitor = valid_id(membership_id), valid_id(visitor_id)
        try:
            if date.fromisoformat(start).isoformat() != start:
                raise ValueError
        except ValueError:
            raise ValueError("Enter a valid start date in YYYY-MM-DD format.") from None
        if status not in STATUSES:
            raise ValueError("Choose a valid membership status.")
        if edit:
            self.change("UPDATE dbo.Membership SET Start_Date = CONVERT(date, ?, 23), [Status] = ? "
                        "WHERE Membership_ID = ? AND Visitor_ID = ?", (start, status, key, visitor))
        else:
            self.change("INSERT INTO dbo.Membership (Membership_ID, Visitor_ID, Start_Date, [Status]) "
                        "VALUES (?, ?, CONVERT(date, ?, 23), ?)", (key, visitor, start, status))

    def delete_visitor(self, key):
        self.change("DELETE FROM dbo.Visitor WHERE Visitor_ID = ?", (valid_id(key),))

    def delete_membership(self, key):
        self.change("DELETE FROM dbo.Membership WHERE Membership_ID = ?", (valid_id(key),))

    def run_query(self, index):
        return self.select(self.queries[index][1])

    def months(self):
        rows = self.select("SELECT DISTINCT CONVERT(char(7), Purchased_At, 126) AS MonthKey "
                           "FROM dbo.Ticket ORDER BY MonthKey DESC")[1]
        return [r[0] for r in rows] + [ALL]

    def sales(self, period):
        # Match Q1's definition and include zero-sales categories for comparison.
        predicate, params = "", ()
        if period != ALL:
            start = date.fromisoformat(period + "-01")
            end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
            predicate = (" AND t.Purchased_At >= CONVERT(datetime2, ?, 23)"
                         " AND t.Purchased_At < CONVERT(datetime2, ?, 23)")
            params = (start.isoformat(), end.isoformat())
        rows = self.select("""
            SELECT tt.Visitor_Category, COUNT(t.Ticket_ID) AS Tickets_Sold,
                   COALESCE(SUM(t.Sale_Price), 0) AS Sales_EGP
            FROM dbo.TicketType AS tt
            LEFT JOIN dbo.Ticket AS t ON tt.TicketType_ID = t.TicketType_ID
                AND t.[Status] IN ('Paid', 'Used') AND t.Sale_Price > 0
            """ + predicate + """
            GROUP BY tt.Visitor_Category
            ORDER BY Sales_EGP DESC, tt.Visitor_Category
        """, params)[1]
        return [(name, int(count), Decimal(str(sales))) for name, count, sales in rows]
