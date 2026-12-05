SELECT (
  SELECT id 
  FROM documents 
  WHERE sha256 = $1 AND status IN ('clean', 'review')
  LIMIT 1
)::INT AS duplicate_of;
  