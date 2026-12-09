UPDATE documents 
SET status = 'failed', reasons = reasons || $2::jsonb
WHERE id = $1
RETURNING id, status, data, reasons;
