const PRICES = {
    'claude-opus-5-5': { input: 4.000, output: 20.000, cache_read: 0.200, cache_write: 5.000 },
    'claude-sonnet-5-5': { input: 2.000, output: 10.000, cache_read: 0.100, cache_write: 2.500 },
    'claude-haiku-5-5': { input: 0.100, output: 0.500, cache_read: 0.010, cache_write: 0.125 },
};

const CURRENCIES = new Set(['USD', 'EUR', 'TZS', 'KES']);

const REQUIRED_BY_TYPE = {
    invoice: ['invoice_number', 'invoice_date', 'supplier_name',
                'customer_name', 'currency', 'subtotal', 'total'],
    receipt: ['invoice_date', 'supplier_name', 'currency', 'total'],
};

const ROW_FIELDS = ['quantity', 'unit_price', 'amount'];

const close = (a, b) => Math.abs(a - b) <= 0.01 + 1e-9;

function checkInvoice(data, today) {
    const problems = [];
    const required = REQUIRED_BY_TYPE[data.document_type] ?? REQUIRED_BY_TYPE.invoice

    for (const f of required) if (data[f] == null) problems.push(`missing_${f}`);

    const rows = data.rows ?? [];
    rows.forEach((row, i) => {
        const idx = i + 1;
        const gaps = ROW_FIELDS.filter(f => row[f] == null);
        if (gaps.length) {
            gaps.forEach(f => problems.push(`missing_${f}_row_${idx}`));
            return;
        }
        if (!close(row.quantity * row.unit_price, row.amount)) problems.push(`row_${idx}_amount_mismatch`);
    });

    const {subtotal, tax, total} = data;
    if (subtotal != null && total != null && !close(subtotal + (tax ?? 0), total)) {
        problems.push('total_mismatch');
    }

    if (rows.length && subtotal != null && rows.every(r => r.amount != null)) {
        const sum = rows.reduce((s, r) => s + r.amount, 0);
        if (!close(sum, subtotal)) problems.push('subtotal_mismatch');
    }

    const dt = data.invoice_date;
    if (dt) {
        const valid = /^\d{4}-\d{2}-\d{2}$/.test(dt) && DateTime.fromISO(dt).isValid;
        if (!valid || dt > today || dt < '2000-01-01') problems.push('bad_date'); 
    }

    if (data.currency && !CURRENCIES.has(data.currency)) problems.push('unknown_currency');
    return problems;
}

const today = $now.toISODate();

return $input.all().map((item, i) => {
    const req = $('BuildRequest').itemMatching(i).json;
    const res = item.json;

    const u = res.usage ?? {};
    const p = PRICES[req.body.model];

    const base = {
        sha256: req.sha256, file_name: req.file_name, model: req.body.model, 
        input_tokens: u.input_tokens ?? null, output_tokens: u.output_tokens ?? null,
        cost_usd: (
            (u.input_tokens ?? 0) * p.input
            + (u.output_tokens ?? 0) * p.output
            + (u.cache_read_input_tokens ?? 0) * p.cache_read
            + (u.cache_creation_input_tokens ?? 0) * p.cache_write
        ) / 1e6,
        seconds: (Date.now() - req.started_at) / 1000,
    };
    const fail = reason => ({ json: { ...base, status: 'failed', reasons: [reason], data: null } });

    if (res.stop_reason === 'refusal') return fail('claude_refused');
    if (res.stop_reason === 'max_tokens') return fail('reply_cut_off');

    const text = (res.content ?? []).find(b => b.type == 'text')?.text;
    if (!text) return fail('no_text_block');

    let data;
    try {
        data = JSON.parse(text);
    } catch {
        return fail('bad_json');
    }

    const flags = checkInvoice(data, today);
    const reasons = data.confidence === 'high' ? flags : [...flags, `confidence_${data.confidence}`];
    const status = flags.length === 0 && data.confidence == 'high' ? 'clean' : 'review';
    return { json: { ...base, status, reasons, data } };
});
