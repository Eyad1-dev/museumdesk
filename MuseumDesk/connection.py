"""Windows authentication for the museum's SQL Server database."""
from contextlib import closing
from pathlib import Path
import os
import pyodbc

ROOT = Path(__file__).resolve().parent
LOCAL = r"localhost\SQLEXPRESS"
DATABASE = "MuseumDB"


def configured_server():
    path = ROOT / "server.txt"
    return path.read_text(encoding="utf-8-sig").strip() if path.exists() else LOCAL


class Server:
    def __init__(self, name=None):
        self.name = name or configured_server()
        if not self.name or any(c in self.name for c in ";{}\n\r"):
            raise ValueError("Enter the SQL Server instance name in server.txt.")
        installed = pyodbc.drivers()
        self.driver = next((driver for driver in ("ODBC Driver 18 for SQL Server",
                             "ODBC Driver 17 for SQL Server") if driver in installed), None)
        if not self.driver:
            raise RuntimeError("Install Microsoft ODBC Driver 18 for SQL Server.")

    def connect(self, database=DATABASE, autocommit=False):
        # Local Express uses a self-signed certificate in the lab setup.
        host = self.name.split("\\")[0].lower()
        local = host in (".", "localhost", "(local)", "(localdb)", os.getenv("COMPUTERNAME", "").lower())
        settings = (
            f"DRIVER={{{self.driver}}};"
            f"SERVER={self.name};"
            f"DATABASE={database};"
            "Trusted_Connection=yes;"
            "Encrypt=yes;"
            f"TrustServerCertificate={'yes' if local else 'no'};"
        )
        return pyodbc.connect(settings, autocommit=autocommit, timeout=6)

    def check(self):
        with closing(self.connect()) as conn:
            cur = conn.cursor()
            cur.execute("SELECT DB_NAME(), CONVERT(varchar(10), SERVERPROPERTY('ProductMajorVersion')), "
                        "(SELECT COUNT(*) FROM dbo.Visitor), (SELECT COUNT(*) FROM dbo.Membership)")
            return tuple(cur.fetchone())
