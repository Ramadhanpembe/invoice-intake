UPDATE documents
SET status = 'duplicate', reasons = $2::jsonb, qbo_bill_id = $3
WHERE id = $1
RETURNING id;
