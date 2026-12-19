-- Giza Plateau National Museum | Team 23
-- Database Deliverable 2 | SQL queries and explanations

USE MuseumDB;
GO


-- Q1. How much did each visitor category spend on tickets? (Aggregate)

SELECT tt.Visitor_Category,
       COUNT(*) AS Tickets_Sold,
       SUM(t.Sale_Price) AS Total_Sales_EGP
FROM Ticket t
JOIN TicketType tt ON t.TicketType_ID = tt.TicketType_ID
WHERE t.[Status] IN ('Paid', 'Used')
  AND t.Sale_Price > 0
GROUP BY tt.Visitor_Category
ORDER BY Total_Sales_EGP DESC, tt.Visitor_Category;

-- Explanation
-- The query groups tickets by visitor category and uses COUNT and SUM to show
-- how many tickets were sold and how much they earned in EGP.
-- It excludes refunds and zero-price tickets, even if a free ticket was used.


-- Q2. Which halls reached at least 85% of their safe capacity? (Aggregate)

SELECT h.Hall_ID, h.Name AS Hall_Name,
       COUNT(*) AS Readings_At_Or_Above_85_Pct,
       MAX(c.People_Count) AS Peak_People_Count
FROM Hall h
JOIN HallCount c ON h.Hall_ID = c.Hall_ID
WHERE c.People_Count >= 0.85 * c.Capacity_At_Reading
GROUP BY h.Hall_ID, h.Name
ORDER BY Readings_At_Or_Above_85_Pct DESC, h.Hall_ID;

-- Explanation
-- Each reading is compared with 85% of the hall's capacity at that time.
-- The query counts qualifying readings per hall and shows the highest headcount.
-- Two consecutive readings above the threshold count separately.


-- Q3. Which provisional reservations hold the most places? (Subquery)

SELECT r.Reservation_ID, o.Name AS Organiser_Name,
       r.Reserved_Size, r.Confirmation_Deadline
FROM GroupReservation r
JOIN GroupOrganiser o ON r.Organiser_ID = o.Organiser_ID
WHERE r.[Status] = 'Provisional'
  AND r.Reserved_Size = (
      SELECT MAX(Reserved_Size)
      FROM GroupReservation
      WHERE [Status] = 'Provisional'
  )
ORDER BY r.Confirmation_Deadline, r.Reservation_ID;

-- Explanation
-- The subquery finds the largest group size among provisional reservations.
-- The outer query lists all reservations of that size that are still provisional,
-- along with the organiser and confirmation deadline.


-- Q4. Which scanned artifacts still need an approved Arabic guide? (Subqueries)

SELECT a.Artifact_ID, a.Name AS Artifact_Name, a.Hall_ID
FROM Artifact a
WHERE EXISTS (
    SELECT 1
    FROM ArtifactScan s
    WHERE s.Artifact_ID = a.Artifact_ID
)
AND NOT EXISTS (
    SELECT 1
    FROM ArtifactGuide g
    JOIN [Language] l ON g.Language_ID = l.Language_ID
    WHERE g.Artifact_ID = a.Artifact_ID
      AND l.Code = 'ar'
      AND g.Approval_Status = 'Approved'
)
ORDER BY a.Hall_ID, a.Artifact_ID;

-- Explanation
-- EXISTS checks that someone scanned the artifact at least once.
-- NOT EXISTS keeps only artifacts without an approved Arabic guide.
-- An artifact appears once even if visitors scanned it several times.


-- Q5. What is the route for each accessible tour? (Join of 3 tables)

SELECT t.Tour_Name, th.Stop_Order, h.Name AS Hall_Name,
       h.[Status] AS Hall_Status
FROM Tour t
JOIN TourHall th ON t.Tour_ID = th.Tour_ID
JOIN Hall h ON th.Hall_ID = h.Hall_ID
WHERE t.Theme = 'Accessible'
ORDER BY t.Tour_ID, th.Stop_Order;

-- Explanation
-- The query joins Tour, TourHall and Hall to list the stops of each accessible tour
-- in visiting order. It shows each hall's status so staff can spot closed stops.


-- Q6. Who is scheduled for an approved research visit? (Join of 4 tables)

SELECT r.Request_ID, r.Visit_Date, p.Name AS Researcher_Name,
       room.Name AS Storage_Room, s.Name AS Supervisor_Name
FROM ResearchRequest r
JOIN Researcher p ON r.Researcher_ID = p.Researcher_ID
JOIN StorageRoom room ON r.Room_ID = room.Room_ID
JOIN Staff s ON r.Supervised_By = s.Staff_ID
WHERE r.[Status] = 'Approved'
ORDER BY r.Visit_Date, r.Request_ID;

-- Explanation
-- The query joins each approved research request to the researcher, storage room
-- and supervising staff member. It lists visits by date so staff can plan ahead.


-- Q7. Which tickets were paid for in more than one payment? (GROUP BY and HAVING)

SELECT tp.Ticket_ID, COUNT(*) AS Payment_Count,
       SUM(tp.Allocated_Amount) AS Total_Paid_EGP
FROM TicketPayment tp
JOIN Payment p ON tp.Payment_ID = p.Payment_ID
WHERE p.Payment_Type = 'Sale'
  AND p.[Status] = 'Completed'
GROUP BY tp.Ticket_ID
HAVING COUNT(*) > 1
ORDER BY Payment_Count DESC, tp.Ticket_ID;

-- Explanation
-- The query counts completed sales for each ticket. HAVING keeps tickets with
-- more than one payment. SUM adds only the amount allocated to that ticket,
-- so a shared payment does not inflate the total. Failed payments and refunds are excluded.


-- Q8. When did sensitive halls exceed their humidity limits? (Join and calculation)

SELECT h.Hall_ID, h.Name AS Hall_Name, r.Recorded_At,
       r.Humidity_Value, h.Humidity_Limit,
       r.Humidity_Value - h.Humidity_Limit AS Excess_Points
FROM Hall h
JOIN HumidityReading r ON h.Hall_ID = r.Hall_ID
WHERE h.Is_Sensitive = 1
  AND r.Humidity_Value > h.Humidity_Limit
ORDER BY Excess_Points DESC, r.Recorded_At, h.Hall_ID, r.Reading_ID;

-- Explanation
-- The query compares each sensitive hall's humidity readings with its own limit.
-- It subtracts the limit from the reading and lists the largest excess first.
-- For example, a reading of 63% against a 55% limit is 8 percentage points over.
