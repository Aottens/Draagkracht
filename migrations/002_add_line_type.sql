ALTER TABLE template ADD COLUMN line_type TEXT NOT NULL DEFAULT 'expense';
ALTER TABLE period_line ADD COLUMN line_type TEXT NOT NULL DEFAULT 'expense';
