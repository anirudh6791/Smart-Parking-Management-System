SELECT *
FROM parking_parkingslot;

#WHERE
SELECT slot_id, floor, vehicle_type, hourly_rate
FROM parking_parkingslot
WHERE hourly_rate > 50;

#DISTINCT AND ORDERBY
SELECT DISTINCT vehicle_type
FROM parking_parkingslot
ORDER BY vehicle_type;

#AGGREGATE FUNCTIONS
SELECT
    COUNT(*) AS total_slots,
    SUM(hourly_rate) AS total_rate,
    AVG(hourly_rate) AS average_rate,
    MAX(hourly_rate) AS highest_rate,
    MIN(hourly_rate) AS lowest_rate
FROM parking_parkingslot;

#GROUPBY
SELECT vehicle_type, COUNT(*) AS total_slots
FROM parking_parkingslot
GROUP BY vehicle_type;

#HAVING
SELECT vehicle_type, COUNT(*) AS total_slots
FROM parking_parkingslot
GROUP BY vehicle_type
HAVING COUNT(*) > 1;

#INNER JOIN
SELECT
    b.name,
    b.vehicle_number,
    s.slot_id,
    b.date,
    b.total_amount
FROM parking_booking b
INNER JOIN parking_parkingslot s
ON b.slot_id = s.id;

#JOIN 3 TABLES
SELECT
    b.name,
    s.slot_id,
    p.amount,
    p.payment_method,
    p.is_paid
FROM parking_booking b
INNER JOIN parking_parkingslot s
ON b.slot_id = s.id
INNER JOIN parking_payment p
ON p.booking_id = b.id;

#LEFT JOIN
SELECT
    b.name,
    b.vehicle_number,
    p.amount,
    p.is_paid
FROM parking_booking b
LEFT JOIN parking_payment p
ON b.id = p.booking_id;

#SUBQUERY
SELECT name, total_amount
FROM parking_booking
WHERE total_amount > (
    SELECT AVG(total_amount)
    FROM parking_booking
);

#INSERT
INSERT INTO parking_parkingfeature
(feature_name, description)
VALUES
('DBMS Demo Feature', 'Temporary record for SQL demonstration');

#UPDATE
UPDATE parking_parkingfeature
SET description = 'Updated description for SQL demonstration'
WHERE feature_name = 'DBMS Demo Feature';

#DELETE
DELETE FROM parking_parkingfeature
WHERE feature_name = 'DBMS Demo Feature';