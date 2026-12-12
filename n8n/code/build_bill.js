const EXPENSE_ACCOUNT_ID = '31';
const HOME_CURRENCY = 'USD';


return $input.all().map((item, i) => {
    const doc = $('LogDocument').itemMatching(i).json;
    const data = doc.data;
    const vendorId = (
        $('FindVendor').itemMatching(i).json.QueryResponse?.Vendor?.[0]?.Id 
        ?? $('CreateVendor').itemMatching(i).json.Vendor?.Id
    );
    const account = { AccountRef: { value: EXPENSE_ACCOUNT_ID } };

    const lines = (data.rows ?? []).map(r => ({
        DetailType: 'AccountBasedExpenseLineDetail',
        Amount: r.amount,
        Description: r.description ?? undefined,
        AccountBasedExpenseLineDetail: account,
    }));

    if (data.tax) {
        lines.push({
            DetailType: 'AccountBasedExpenseLineDetail', Amount: data.tax,
            Description: 'Tax', AccountBasedExpenseLineDetail: account,
        });
    }

    let rate;
    if (data.currency !== HOME_CURRENCY) {
        rate = $('GetRate').itemMatching(i).json.ExchangeRate?.Rate;
        if (!rate) throw new Error(`QuickBooks has no ${data.currency} rate for ${data.invoice_date}`);
    }

    return {
        json: {
            bill: {
                VendorRef: { value: vendorId },
                CurrencyRef: { value: data.currency },
                ExchangeRate: rate,
                TxnDate: data.invoice_date,
                DocNumber: data.invoice_number?.slice(0, 21),
                PrivateNote: `invoice-intake document ${doc.id}`,
                Line: lines,
            }
        }
    };
});
