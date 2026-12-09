INSERT INTO documents (
    sha256, file_name, status, reasons, data, model,
    input_tokens, output_tokens, cost_usd, seconds, sender)
VALUES ($1, $2, $3, $4::jsonb, $5::jsonb, $6, $7, $8, $9, $10, $11)
RETURNING id, status, data, reasons;
