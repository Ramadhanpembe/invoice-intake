SELECT (
  SELECT id 
  FROM documents 
  WHERE sha256 = $1 AND status IN ('clean', 'review', 'approved', 'rejected')
  LIMIT 1
)::INT AS duplicate_of;
  