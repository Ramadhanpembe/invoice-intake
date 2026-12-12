return $input.all().map((item, i) => {
    const data = $('LogDocument').itemMatching(i).json.data;
    const bills = item.json.QueryResponse?.Bill ?? [];
    const match = data.invoice_number
        ? bills[0]
        : bills.find(b => Math.abs(b.TotalAmt - data.total) <= 0.01);
    return { json: { existing_bill_id: match?.Id ?? null } };
});
