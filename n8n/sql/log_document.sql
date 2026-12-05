INSERT INTO documents (
    sha256, file_name, status, reasons, data, model,
    input_tokens, output_tokens, cost_usd, seconds)
VALUES ($1, $2, $3, $4::jsonb, $5::jsonb, $6, $7, $8, $9, $10)
RETURNING id, status, data, reasons;
