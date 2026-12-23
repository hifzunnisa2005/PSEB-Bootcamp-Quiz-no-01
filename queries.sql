-- Example SQLite queries for the lending system.
-- Suggested tables:
-- students(student_id, name, final_year, unpaid_fines)
-- items(item_code, name, available_stock)

-- Select student and item records
SELECT student_id, name, final_year, unpaid_fines
FROM students;

SELECT item_code, name, available_stock
FROM items;

-- Insert a student and an item
INSERT INTO students (student_id, name, final_year, unpaid_fines)
VALUES ('S009', 'New Student', 0, 0);

INSERT INTO items (item_code, name, available_stock)
VALUES ('EQ03511', 'Soldering iron', 2);

-- Update a student's fine balance and an item's available stock
UPDATE students
SET unpaid_fines = 35
WHERE student_id = 'S009';

UPDATE items
SET available_stock = 1
WHERE item_code = 'EQ03511';

-- Delete a student and an item
DELETE FROM students
WHERE student_id = 'S009';

DELETE FROM items
WHERE item_code = 'EQ03511';
