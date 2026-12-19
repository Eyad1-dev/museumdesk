-- Team 23 | Giza Plateau National Museum
-- Run once on a server where MuseumDB does not exist.

CREATE DATABASE MuseumDB;
GO
USE MuseumDB;
GO

-- 1. Tickets and group reservations

-- One row per visitor. A phone number can start with zero.
CREATE TABLE Visitor
(
    Visitor_ID  INT             NOT NULL,
    Name        NVARCHAR(120)   NOT NULL,
    Phone       NVARCHAR(25)    NULL,

    CONSTRAINT PK_Visitor PRIMARY KEY (Visitor_ID)
);

CREATE TABLE TicketType
(
    TicketType_ID     INT             NOT NULL,
    Visitor_Category  NVARCHAR(80)    NOT NULL,
    Require_ID_Check  BIT             NOT NULL,

    CONSTRAINT PK_TicketType PRIMARY KEY (TicketType_ID),
    CONSTRAINT UQ_TicketType_Visitor_Category UNIQUE (Visitor_Category)
);

-- A ticket type can have a new price on a different date.
CREATE TABLE TicketPrice
(
    Price_ID       INT             NOT NULL,
    TicketType_ID  INT             NOT NULL,
    Price          DECIMAL(12,2)   NOT NULL,
    Start_Date     DATE            NOT NULL,

    CONSTRAINT PK_TicketPrice PRIMARY KEY (Price_ID),
    CONSTRAINT UQ_TicketPrice_TicketType_ID_Start_Date UNIQUE (TicketType_ID, Start_Date),
    CONSTRAINT FK_TicketPrice_TicketType_ID
        FOREIGN KEY (TicketType_ID) REFERENCES TicketType (TicketType_ID),
    CONSTRAINT CK_TicketPrice_Price CHECK (Price >= 0)
);

-- DATEPART reads part of a time. Slots start on the hour or half hour.
CREATE TABLE EntrySlot
(
    Slot_ID     INT             NOT NULL,
    Slot_Date   DATE            NOT NULL,
    Start_Time  TIME(0)         NOT NULL,
    Capacity    INT             NOT NULL,

    CONSTRAINT PK_EntrySlot PRIMARY KEY (Slot_ID),
    CONSTRAINT UQ_EntrySlot_Slot_Date_Start_Time UNIQUE (Slot_Date, Start_Time),
    CONSTRAINT CK_EntrySlot_Capacity CHECK (Capacity > 0),
    CONSTRAINT CK_EntrySlot_Start_Time
        CHECK (
            DATEPART(MINUTE, Start_Time) IN (0, 30)
            AND DATEPART(SECOND, Start_Time) = 0
        )
);

CREATE TABLE GroupOrganiser
(
    Organiser_ID    INT             NOT NULL,
    Name            NVARCHAR(150)   NOT NULL,
    Organiser_Type  NVARCHAR(60)    NOT NULL,

    CONSTRAINT PK_GroupOrganiser PRIMARY KEY (Organiser_ID),
    CONSTRAINT CK_GroupOrganiser_Organiser_Type
        CHECK (Organiser_Type IN ('Tour Operator', 'School'))
);

-- A confirmed group has a final size. Other groups leave it NULL.
CREATE TABLE GroupReservation
(
    Reservation_ID         INT             NOT NULL,
    Organiser_ID           INT             NOT NULL,
    Reserved_Size          INT             NOT NULL,
    Confirmed_Size         INT             NULL,
    Confirmation_Deadline  DATETIME2(0)    NULL,
    Slot_ID                INT             NOT NULL,
    [Status]               NVARCHAR(30)    NOT NULL,

    CONSTRAINT PK_GroupReservation PRIMARY KEY (Reservation_ID),
    -- Ticket references these two columns together.
    CONSTRAINT UQ_GroupReservation_Reservation_ID_Slot_ID UNIQUE (Reservation_ID, Slot_ID),
    CONSTRAINT FK_GroupReservation_Organiser_ID
        FOREIGN KEY (Organiser_ID) REFERENCES GroupOrganiser (Organiser_ID),
    CONSTRAINT FK_GroupReservation_Slot_ID
        FOREIGN KEY (Slot_ID) REFERENCES EntrySlot (Slot_ID),
    CONSTRAINT CK_GroupReservation_Reserved_Size CHECK (Reserved_Size > 0),
    CONSTRAINT CK_GroupReservation_Confirmed_Size CHECK (Confirmed_Size > 0),
    CONSTRAINT CK_GroupReservation_Status
        CHECK (
            ([Status] = 'Confirmed' AND Confirmed_Size IS NOT NULL)
            OR
            ([Status] IN ('Provisional', 'Expired', 'Cancelled') AND Confirmed_Size IS NULL)
        )
);

-- Individual tickets have no reservation. Group tickets use the slot of their reservation.
CREATE TABLE Ticket
(
    Ticket_ID         INT             NOT NULL,
    Visitor_ID        INT             NOT NULL,
    TicketType_ID     INT             NOT NULL,
    QR_Code           NVARCHAR(200)   NOT NULL,
    Purchase_Channel  NVARCHAR(40)    NOT NULL,
    ID_Check_Result   NVARCHAR(40)    NOT NULL,
    [Status]          NVARCHAR(30)    NOT NULL,
    Purchased_At      DATETIME2(0)    NOT NULL,
    Sale_Price        DECIMAL(12,2)   NOT NULL,
    Slot_ID           INT             NOT NULL,
    Reservation_ID    INT             NULL,

    CONSTRAINT PK_Ticket PRIMARY KEY (Ticket_ID),
    CONSTRAINT UQ_Ticket_QR_Code UNIQUE (QR_Code),
    CONSTRAINT FK_Ticket_Visitor_ID FOREIGN KEY (Visitor_ID) REFERENCES Visitor (Visitor_ID),
    CONSTRAINT FK_Ticket_TicketType_ID
        FOREIGN KEY (TicketType_ID) REFERENCES TicketType (TicketType_ID),
    CONSTRAINT FK_Ticket_Slot_ID FOREIGN KEY (Slot_ID) REFERENCES EntrySlot (Slot_ID),
    -- The reservation and slot must match the same row.
    CONSTRAINT FK_Ticket_Reservation_ID_Slot_ID
        FOREIGN KEY (Reservation_ID, Slot_ID) REFERENCES GroupReservation (Reservation_ID, Slot_ID),
    CONSTRAINT CK_Ticket_Purchase_Channel
        CHECK (Purchase_Channel IN ('Online', 'Gate', 'Ministry')),
    CONSTRAINT CK_Ticket_Sale_Price CHECK (Sale_Price >= 0),
    CONSTRAINT CK_Ticket_Status
        CHECK (
            (Sale_Price = 0 AND [Status] IN ('Free', 'Used'))
            OR
            (Sale_Price > 0 AND [Status] IN ('Paid', 'Used', 'Refunded'))
        )
);

-- Use a positive amount for both sales and refunds.
CREATE TABLE Payment
(
    Payment_ID    INT             NOT NULL,
    Method        NVARCHAR(50)    NOT NULL,
    Amount        DECIMAL(12,2)   NOT NULL,
    Payment_Type  NVARCHAR(30)    NOT NULL,
    [Status]      NVARCHAR(30)    NOT NULL,
    Paid_At       DATETIME2(0)    NOT NULL,

    CONSTRAINT PK_Payment PRIMARY KEY (Payment_ID),
    CONSTRAINT CK_Payment_Amount CHECK (Amount > 0),
    CONSTRAINT CK_Payment_Payment_Type CHECK (Payment_Type IN ('Sale', 'Refund')),
    CONSTRAINT CK_Payment_Status CHECK ([Status] IN ('Completed', 'Failed'))
);

-- One payment can cover several tickets. A ticket can also have several payments.
CREATE TABLE TicketPayment
(
    Ticket_ID         INT             NOT NULL,
    Payment_ID        INT             NOT NULL,
    Allocated_Amount  DECIMAL(12,2)   NOT NULL,

    CONSTRAINT PK_TicketPayment PRIMARY KEY (Ticket_ID, Payment_ID),
    CONSTRAINT FK_TicketPayment_Ticket_ID
        FOREIGN KEY (Ticket_ID) REFERENCES Ticket (Ticket_ID),
    CONSTRAINT FK_TicketPayment_Payment_ID
        FOREIGN KEY (Payment_ID) REFERENCES Payment (Payment_ID),
    CONSTRAINT CK_TicketPayment_Allocated_Amount CHECK (Allocated_Amount > 0)
);

-- 2. Halls, staff and crowd monitoring

CREATE TABLE Staff
(
    Staff_ID  INT             NOT NULL,
    Name      NVARCHAR(120)   NOT NULL,
    [Role]    NVARCHAR(80)    NOT NULL,

    CONSTRAINT PK_Staff PRIMARY KEY (Staff_ID)
);

CREATE TABLE Hall
(
    Hall_ID               INT             NOT NULL,
    Name                  NVARCHAR(120)   NOT NULL,
    Safe_Capacity         INT             NOT NULL,
    [Status]              NVARCHAR(30)    NOT NULL,
    Is_Sensitive          BIT             NOT NULL,
    Humidity_Limit        DECIMAL(5,2)    NULL,
    Normal_Entry_Per_Min  INT             NOT NULL,

    CONSTRAINT PK_Hall PRIMARY KEY (Hall_ID),
    CONSTRAINT CK_Hall_Safe_Capacity CHECK (Safe_Capacity > 0),
    CONSTRAINT CK_Hall_Normal_Entry_Per_Min CHECK (Normal_Entry_Per_Min > 0),
    CONSTRAINT CK_Hall_Humidity_Limit CHECK (Humidity_Limit BETWEEN 0 AND 100),
    CONSTRAINT CK_Hall_Is_Sensitive CHECK (Is_Sensitive = 0 OR Humidity_Limit IS NOT NULL)
);

-- Keep the capacity at the time of the count, even if the hall capacity changes later.
CREATE TABLE HallCount
(
    Count_ID             INT             NOT NULL,
    Recorded_At          DATETIME2(0)    NOT NULL,
    People_Count         INT             NOT NULL,
    Capacity_At_Reading  INT             NOT NULL,
    Hall_ID              INT             NOT NULL,

    CONSTRAINT PK_HallCount PRIMARY KEY (Count_ID),
    CONSTRAINT FK_HallCount_Hall_ID FOREIGN KEY (Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT CK_HallCount_People_Count CHECK (People_Count >= 0),
    CONSTRAINT CK_HallCount_Capacity_At_Reading CHECK (Capacity_At_Reading > 0)
);

CREATE TABLE HumidityReading
(
    Reading_ID      INT             NOT NULL,
    Recorded_At     DATETIME2(0)    NOT NULL,
    Humidity_Value  DECIMAL(5,2)    NOT NULL,
    Hall_ID         INT             NOT NULL,

    CONSTRAINT PK_HumidityReading PRIMARY KEY (Reading_ID),
    CONSTRAINT FK_HumidityReading_Hall_ID FOREIGN KEY (Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT CK_HumidityReading_Humidity_Value CHECK (Humidity_Value BETWEEN 0 AND 100)
);

-- A stay is anonymous. The exit time is unknown until the person leaves.
CREATE TABLE HallStay
(
    Stay_ID     INT             NOT NULL,
    Hall_ID     INT             NOT NULL,
    Entered_At  DATETIME2(0)    NOT NULL,
    Exited_At   DATETIME2(0)    NULL,

    CONSTRAINT PK_HallStay PRIMARY KEY (Stay_ID),
    CONSTRAINT FK_HallStay_Hall_ID FOREIGN KEY (Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT CK_HallStay_Exited_At CHECK (Exited_At IS NULL OR Exited_At >= Entered_At)
);

CREATE TABLE Elevator
(
    Elevator_ID   INT             NOT NULL,
    Location      NVARCHAR(150)   NOT NULL,
    [Status]      NVARCHAR(40)    NOT NULL,
    Last_Updated  DATETIME2(0)    NOT NULL,
    Updated_By    INT             NULL,

    CONSTRAINT PK_Elevator PRIMARY KEY (Elevator_ID),
    CONSTRAINT FK_Elevator_Updated_By FOREIGN KEY (Updated_By) REFERENCES Staff (Staff_ID)
);

-- The two halls must be different. Record a two-way route once.
CREATE TABLE HallConnection
(
    Connection_ID  INT             NOT NULL,
    From_Hall_ID   INT             NOT NULL,
    To_Hall_ID     INT             NOT NULL,
    Is_Step_Free   BIT             NOT NULL,
    [Status]       NVARCHAR(40)    NOT NULL,
    Elevator_ID    INT             NULL,

    CONSTRAINT PK_HallConnection PRIMARY KEY (Connection_ID),
    CONSTRAINT FK_HallConnection_From_Hall_ID
        FOREIGN KEY (From_Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT FK_HallConnection_To_Hall_ID
        FOREIGN KEY (To_Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT FK_HallConnection_Elevator_ID
        FOREIGN KEY (Elevator_ID) REFERENCES Elevator (Elevator_ID),
    CONSTRAINT CK_HallConnection_Halls CHECK (From_Hall_ID <> To_Hall_ID)
);

CREATE TABLE HallRestriction
(
    Restriction_ID    INT             NOT NULL,
    Hall_ID           INT             NOT NULL,
    Restriction_Type  NVARCHAR(60)    NOT NULL,
    Reason            NVARCHAR(500)   NOT NULL,
    Start_Time        DATETIME2(0)    NOT NULL,
    End_Time          DATETIME2(0)    NULL,
    Opened_By         INT             NULL,
    Cleared_By        INT             NULL,

    CONSTRAINT PK_HallRestriction PRIMARY KEY (Restriction_ID),
    CONSTRAINT FK_HallRestriction_Hall_ID FOREIGN KEY (Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT FK_HallRestriction_Opened_By
        FOREIGN KEY (Opened_By) REFERENCES Staff (Staff_ID),
    CONSTRAINT FK_HallRestriction_Cleared_By
        FOREIGN KEY (Cleared_By) REFERENCES Staff (Staff_ID),
    CONSTRAINT CK_HallRestriction_End_Time
        CHECK (End_Time IS NULL OR End_Time >= Start_Time)
);

-- 3. Tours, artifacts and guides

CREATE TABLE Tour
(
    Tour_ID         INT             NOT NULL,
    Tour_Name       NVARCHAR(150)   NOT NULL,
    Theme           NVARCHAR(120)   NOT NULL,
    Duration_Hours  DECIMAL(5,2)    NOT NULL,

    CONSTRAINT PK_Tour PRIMARY KEY (Tour_ID),
    CONSTRAINT CK_Tour_Duration_Hours CHECK (Duration_Hours > 0)
);

-- Each hall and each stop number can appear only once in the same tour.
CREATE TABLE TourHall
(
    Tour_ID     INT             NOT NULL,
    Hall_ID     INT             NOT NULL,
    Stop_Order  INT             NOT NULL,

    CONSTRAINT PK_TourHall PRIMARY KEY (Tour_ID, Hall_ID),
    CONSTRAINT UQ_TourHall_Tour_ID_Stop_Order UNIQUE (Tour_ID, Stop_Order),
    CONSTRAINT FK_TourHall_Tour_ID FOREIGN KEY (Tour_ID) REFERENCES Tour (Tour_ID),
    CONSTRAINT FK_TourHall_Hall_ID FOREIGN KEY (Hall_ID) REFERENCES Hall (Hall_ID),
    CONSTRAINT CK_TourHall_Stop_Order CHECK (Stop_Order > 0)
);

CREATE TABLE Artifact
(
    Artifact_ID          INT             NOT NULL,
    Name                 NVARCHAR(200)   NOT NULL,
    Model_3D_File        NVARCHAR(500)   NOT NULL,
    AR_Viewing_Location  NVARCHAR(200)   NOT NULL,
    Hall_ID              INT             NOT NULL,

    CONSTRAINT PK_Artifact PRIMARY KEY (Artifact_ID),
    CONSTRAINT FK_Artifact_Hall_ID FOREIGN KEY (Hall_ID) REFERENCES Hall (Hall_ID)
);

CREATE TABLE ArtifactScan
(
    Scan_ID      INT             NOT NULL,
    Scanned_At   DATETIME2(0)    NOT NULL,
    Artifact_ID  INT             NOT NULL,

    CONSTRAINT PK_ArtifactScan PRIMARY KEY (Scan_ID),
    CONSTRAINT FK_ArtifactScan_Artifact_ID
        FOREIGN KEY (Artifact_ID) REFERENCES Artifact (Artifact_ID)
);

CREATE TABLE [Language]
(
    Language_ID    INT             NOT NULL,
    Language_Name  NVARCHAR(80)    NOT NULL,
    Code           NVARCHAR(20)    NOT NULL,

    CONSTRAINT PK_Language PRIMARY KEY (Language_ID),
    CONSTRAINT UQ_Language_Code UNIQUE (Code)
);

-- Keep one current guide per artifact and language.
CREATE TABLE ArtifactGuide
(
    Guide_ID         INT             NOT NULL,
    Language_ID      INT             NOT NULL,
    Guide_Text       NVARCHAR(MAX)   NOT NULL,
    Audio_File       NVARCHAR(500)   NOT NULL,
    Approval_Status  NVARCHAR(30)    NOT NULL,
    Approved_At      DATETIME2(0)    NULL,
    Written_By       INT             NOT NULL,
    Approved_By      INT             NULL,
    Artifact_ID      INT             NOT NULL,

    CONSTRAINT PK_ArtifactGuide PRIMARY KEY (Guide_ID),
    CONSTRAINT UQ_ArtifactGuide_Artifact_ID_Language_ID UNIQUE (Artifact_ID, Language_ID),
    CONSTRAINT FK_ArtifactGuide_Language_ID
        FOREIGN KEY (Language_ID) REFERENCES [Language] (Language_ID),
    CONSTRAINT FK_ArtifactGuide_Written_By
        FOREIGN KEY (Written_By) REFERENCES Staff (Staff_ID),
    CONSTRAINT FK_ArtifactGuide_Approved_By
        FOREIGN KEY (Approved_By) REFERENCES Staff (Staff_ID),
    CONSTRAINT FK_ArtifactGuide_Artifact_ID
        FOREIGN KEY (Artifact_ID) REFERENCES Artifact (Artifact_ID),
    CONSTRAINT CK_ArtifactGuide_Approval_Status
        CHECK (
            (Approval_Status = 'Approved' AND Approved_By IS NOT NULL AND Approved_At IS NOT NULL)
            OR
            (Approval_Status IN ('Pending', 'Returned') AND Approved_By IS NULL AND Approved_At IS NULL)
        )
);

-- 4. Memberships, events and visitor services

-- A visitor may have one membership or none.
CREATE TABLE Membership
(
    Membership_ID  INT             NOT NULL,
    Start_Date     DATE            NOT NULL,
    [Status]       NVARCHAR(30)    NOT NULL,
    Visitor_ID     INT             NOT NULL,

    CONSTRAINT PK_Membership PRIMARY KEY (Membership_ID),
    CONSTRAINT UQ_Membership_Visitor_ID UNIQUE (Visitor_ID),
    CONSTRAINT FK_Membership_Visitor_ID
        FOREIGN KEY (Visitor_ID) REFERENCES Visitor (Visitor_ID),
    CONSTRAINT CK_Membership_Status
        CHECK ([Status] IN ('Active', 'Inactive', 'Expired', 'Cancelled', 'Suspended'))
);

CREATE TABLE [Event]
(
    Event_ID    INT             NOT NULL,
    Event_Name  NVARCHAR(160)   NOT NULL,
    Event_Date  DATE            NOT NULL,

    CONSTRAINT PK_Event PRIMARY KEY (Event_ID)
);

-- A membership gets at most one invitation to each event.
CREATE TABLE EventInvitation
(
    Membership_ID  INT             NOT NULL,
    Sent_At        DATETIME2(0)    NOT NULL,
    Event_ID       INT             NOT NULL,

    CONSTRAINT PK_EventInvitation PRIMARY KEY (Membership_ID, Event_ID),
    CONSTRAINT FK_EventInvitation_Membership_ID
        FOREIGN KEY (Membership_ID) REFERENCES Membership (Membership_ID),
    CONSTRAINT FK_EventInvitation_Event_ID
        FOREIGN KEY (Event_ID) REFERENCES [Event] (Event_ID)
);

CREATE TABLE Researcher
(
    Researcher_ID  INT             NOT NULL,
    Name           NVARCHAR(120)   NOT NULL,
    Institution    NVARCHAR(160)   NOT NULL,

    CONSTRAINT PK_Researcher PRIMARY KEY (Researcher_ID)
);

CREATE TABLE StorageRoom
(
    Room_ID  INT             NOT NULL,
    Name     NVARCHAR(100)   NOT NULL,

    CONSTRAINT PK_StorageRoom PRIMARY KEY (Room_ID)
);

-- DATEDIFF counts calendar days. Both the request and approval must be at least a week before the visit.
CREATE TABLE ResearchRequest
(
    Request_ID     INT             NOT NULL,
    Researcher_ID  INT             NOT NULL,
    Request_Date   DATE            NOT NULL,
    Visit_Date     DATE            NOT NULL,
    [Status]       NVARCHAR(30)    NOT NULL,
    Approved_At    DATETIME2(0)    NULL,
    Approved_By    INT             NULL,
    Supervised_By  INT             NULL,
    Room_ID        INT             NOT NULL,

    CONSTRAINT PK_ResearchRequest PRIMARY KEY (Request_ID),
    CONSTRAINT FK_ResearchRequest_Researcher_ID
        FOREIGN KEY (Researcher_ID) REFERENCES Researcher (Researcher_ID),
    CONSTRAINT FK_ResearchRequest_Approved_By
        FOREIGN KEY (Approved_By) REFERENCES Staff (Staff_ID),
    CONSTRAINT FK_ResearchRequest_Supervised_By
        FOREIGN KEY (Supervised_By) REFERENCES Staff (Staff_ID),
    CONSTRAINT FK_ResearchRequest_Room_ID
        FOREIGN KEY (Room_ID) REFERENCES StorageRoom (Room_ID),
    CONSTRAINT CK_ResearchRequest_Status
        CHECK ([Status] IN ('Pending', 'Approved', 'Rejected', 'Cancelled')),
    CONSTRAINT CK_ResearchRequest_Visit_Date
        CHECK (DATEDIFF(DAY, Request_Date, Visit_Date) >= 7),
    CONSTRAINT CK_ResearchRequest_Approved_At
        CHECK (Approved_At IS NULL OR Approved_At >= Request_Date),
    CONSTRAINT CK_ResearchRequest_Approval
        CHECK (
            [Status] <> 'Approved'
            OR
            (Approved_By IS NOT NULL AND Supervised_By IS NOT NULL
             AND Approved_At IS NOT NULL AND DATEDIFF(DAY, Approved_At, Visit_Date) >= 7)
        )
);

CREATE TABLE LostChildAlert
(
    Alert_ID     INT             NOT NULL,
    Description  NVARCHAR(500)   NOT NULL,
    Reported_At  DATETIME2(0)    NOT NULL,
    Location     NVARCHAR(150)   NOT NULL,
    [Status]     NVARCHAR(30)    NOT NULL,
    Reported_By  INT             NOT NULL,

    CONSTRAINT PK_LostChildAlert PRIMARY KEY (Alert_ID),
    CONSTRAINT FK_LostChildAlert_Reported_By
        FOREIGN KEY (Reported_By) REFERENCES Staff (Staff_ID)
);

CREATE TABLE LostItem
(
    Item_ID      INT             NOT NULL,
    Recorded_By  INT             NOT NULL,
    Description  NVARCHAR(500)   NOT NULL,
    Reported_At  DATETIME2(0)    NOT NULL,
    Found_At     DATETIME2(0)    NULL,
    Location     NVARCHAR(150)   NOT NULL,
    [Status]     NVARCHAR(30)    NOT NULL,

    CONSTRAINT PK_LostItem PRIMARY KEY (Item_ID),
    CONSTRAINT FK_LostItem_Recorded_By FOREIGN KEY (Recorded_By) REFERENCES Staff (Staff_ID)
);
