-- Insert test users for fraud detection testing
USE fraud_detection_ai;

-- Add sample users
INSERT INTO users (name, email, card_number, card_limit) VALUES
('John Doe', 'john.doe@email.com', '4532-1234-5678-9010', 100000.00),
('Jane Smith', 'jane.smith@email.com', '5412-9876-5432-1098', 150000.00),
('Robert Johnson', 'robert.j@email.com', '3782-8765-4321-0987', 200000.00),
('Emily Davis', 'emily.davis@email.com', '6011-2345-6789-0123', 75000.00),
('Michael Brown', 'michael.b@email.com', '3714-4567-8901-2345', 120000.00);

-- Verify users were added
SELECT * FROM users;
