INSERT INTO review_queue (document_id, data, reasons) 
VALUES ($1, $2::jsonb, $3::jsonb)
RETURNING id;
