UPDATE documents
SET status  = CASE WHEN qbo_bill_id = $3 THEN status  ELSE 'duplicate' END,
    reasons = CASE WHEN qbo_bill_id = $3 THEN reasons ELSE $2::jsonb END,
    qbo_bill_id = $3
WHERE id = $1
RETURNING id,
          CASE WHEN status = 'duplicate' THEN 'duplicate' ELSE 'posted' END AS status,
          qbo_bill_id AS bill_id;
          