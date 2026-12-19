# MuseumDesk

**SQL Server · T-SQL · Python · Tkinter · pyodbc · ReportLab**

MuseumDesk is a desktop application for the Giza Plateau National Museum case study. Staff can manage visitors and memberships, explore eight questions about museum operations, and export ticket sales reports.

[Explore the schema](#database-design) · [Browse the queries](#eight-questions-for-the-museum) · [View the sample PDF](MuseumDesk/reports/Ticket_Sales_December_2026.pdf) · [Run locally](#run-locally)

**My contribution** — I'm [Eyad Elgebaly](https://github.com/Eyad1-dev). I implemented the [31-table SQL Server database](MuseumDesk/sql/01_Create_MuseumDB.sql), prepared [2,314 fictional sample records](MuseumDesk/sql/02_Sample_Data.sql), and wrote the [eight queries and their explanations](MuseumDesk/sql/03_SQL_Queries.sql). The desktop application brings together the work of **Team 23** at Egypt University of Informatics.

## Which tickets generated the most revenue?

In the December 2026 sample, Egyptian adults bought the most tickets **(64)**. International adults bought **41** tickets and accounted for **66% of revenue**. The report groups sales by purchase date and counts each paid or used ticket with a positive sale price once.

<p align="center">
  <a href="MuseumDesk/reports/Ticket_Sales_December_2026.pdf">
    <img src="docs/ticket-sales.png" width="610" alt="December 2026 sample report showing 146 tickets, EGP 24,850 in sales and an average ticket price of EGP 170.21">
  </a>
</p>

## Database design

### One payment can cover three tickets. One ticket can take two payments.

In the sample data, payment 1 covers tickets 1, 2 and 3 for EGP 100, 100 and 50 respectively. Assigning the full EGP 250 to each ticket would triple the recorded amount. The [`TicketPayment` table](MuseumDesk/sql/01_Create_MuseumDB.sql#L154-L167) stores the amount allocated to each ticket and payment pair.

[Query 7](MuseumDesk/sql/03_SQL_Queries.sql#L119-L134) looks for the reverse case. It returns **ticket 5**, paid in two installments of EGP 60 and EGP 40.

```sql
SELECT tp.Ticket_ID, COUNT(*) AS Payment_Count,
       SUM(tp.Allocated_Amount) AS Total_Paid_EGP
FROM TicketPayment tp
JOIN Payment p ON tp.Payment_ID = p.Payment_ID
WHERE p.Payment_Type = 'Sale'
  AND p.[Status] = 'Completed'
GROUP BY tp.Ticket_ID
HAVING COUNT(*) > 1
ORDER BY Payment_Count DESC, tp.Ticket_ID;
```

Two other design choices protect the meaning of the data.

- **Group reservations.** A [composite foreign key](MuseumDesk/sql/01_Create_MuseumDB.sql#L120-L126) requires a group ticket to use the same entry slot as its reservation.
- **Crowd monitoring.** Each [hall count](MuseumDesk/sql/01_Create_MuseumDB.sql#L198-L210) stores the capacity at the time of the reading. Changing a hall's capacity later preserves the historical occupancy calculation.

### Schema diagrams

The diagrams group related tables by museum activity. The [creation script](MuseumDesk/sql/01_Create_MuseumDB.sql) contains the exact column names, types and constraints.

| Area | Preview | Editable source |
| --- | --- | --- |
| Tickets, payments and group reservations | [View diagram](docs/schema/tickets-and-reservations.jpeg) | [draw.io](docs/schema/tickets-and-reservations.drawio) |
| Halls, crowd monitoring and routes | [View diagram](docs/schema/halls-and-routes.jpeg) | [draw.io](docs/schema/halls-and-routes.drawio) |
| Artifacts, guides and tours | [View diagram](docs/schema/artifacts-and-tours.jpeg) | [draw.io](docs/schema/artifacts-and-tours.drawio) |
| Memberships, research and visitor assistance | [View diagram](docs/schema/membership-and-research.jpeg) | [draw.io](docs/schema/membership-and-research.drawio) |

## Eight questions for the museum

Each link opens the SQL and its explanation. The results below use the full sample dataset across November and December 2026.

| Query | Question | Sample result |
| --- | --- | --- |
| [Q1](MuseumDesk/sql/03_SQL_Queries.sql#L8-L23) | How much did each visitor category spend? | EGP 32,250 across 188 tickets |
| [Q2](MuseumDesk/sql/03_SQL_Queries.sql#L26-L40) | Which halls reached 85% of capacity? | 44 readings across 18 halls |
| [Q3](MuseumDesk/sql/03_SQL_Queries.sql#L43-L60) | Which provisional reservation holds the most places? | Sandstone Journeys, 18 places |
| [Q4](MuseumDesk/sql/03_SQL_Queries.sql#L63-L85) | Which scanned artifacts lack an approved Arabic guide? | 25 artifacts |
| [Q5](MuseumDesk/sql/03_SQL_Queries.sql#L88-L100) | Which halls are on accessible tours, and in what order? | 7 stops |
| [Q6](MuseumDesk/sql/03_SQL_Queries.sql#L103-L116) | Who is scheduled for a supervised research visit? | 11 approved visits |
| [Q7](MuseumDesk/sql/03_SQL_Queries.sql#L119-L134) | Which tickets had multiple completed payments? | Ticket 5, EGP 100 in two payments |
| [Q8](MuseumDesk/sql/03_SQL_Queries.sql#L137) | When did sensitive halls exceed their humidity limits? | 6 readings, with the largest excess at 8 percentage points |

The [desktop app](MuseumDesk/database.py) reads the queries and explanations directly from the SQL file. Select a question in **SQL queries**, then choose **View SQL** to inspect it or **Export CSV** to save its results.

## Run locally

The database scripts work independently of the desktop app. To run the full project on Windows, use SQL Server with Windows Authentication, SQL Server Management Studio (SSMS), Python 3.12 with Tkinter, and Microsoft ODBC Driver 17 or 18 for SQL Server.

### 1. Get the project

```powershell
git clone https://github.com/Eyad1-dev/museumdesk.git
cd museumdesk
```

### 2. Create and populate MuseumDB

Choose a SQL Server instance where **`MuseumDB` does not already exist**. In SSMS, open and execute each script in order on the same instance. Run the first two scripts once.

| Script | Purpose |
| --- | --- |
| [01_Create_MuseumDB.sql](MuseumDesk/sql/01_Create_MuseumDB.sql) | Create the database, tables and constraints. |
| [02_Sample_Data.sql](MuseumDesk/sql/02_Sample_Data.sql) | Populate the tables with fictional data. |
| [03_SQL_Queries.sql](MuseumDesk/sql/03_SQL_Queries.sql) | Run all eight read-only queries. Repeat as needed. |

### 3. Launch the desktop app

The default instance is `localhost\SQLEXPRESS`. For a different instance, copy [server.example.txt](MuseumDesk/server.example.txt) to `MuseumDesk/server.txt` and replace its contents with the server name shown in SSMS. The app uses your Windows account. Git ignores the local configuration file.

Double-click **Run Museum.cmd** inside `MuseumDesk`, or run this from the repository root.

```powershell
& ".\MuseumDesk\Run Museum.cmd"
```

The launcher prepares a Python virtual environment and installs the [required packages](MuseumDesk/requirements.txt) on first use.

<details>
<summary>Manual setup in PowerShell</summary>

```powershell
cd MuseumDesk
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

</details>

### 4. Try the sample data

- **Visitors and Memberships** start with 80 visitors and 20 memberships. Add a visitor, assign a membership, then edit its status. To undo the demo, delete the new membership before deleting its visitor.
- **SQL queries** → **Q7** returns one row for ticket 5.
- **Ticket sales** → **December 2026** shows 146 tickets and EGP 24,850. Choose **Export PDF** and save under a new filename to keep the original example.

---

**Team 23** · Database Systems · Egypt University of Informatics · Fall 2026
