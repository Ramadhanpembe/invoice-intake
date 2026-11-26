Extract the attached document into the schema.

Before you answer, check your draft against the page:

1. The invoice number, date, supplier and customer match what is printed, with labels removed and the date in `YYYY-MM-DD`.
2. There is one row for each line in the item table, in printed order, and no row for subtotal, tax or total lines.
3. Your row amounts sum to the printed subtotal, and subtotal plus tax equals the printed total, within 0.01. If either check fails, read the figures involved again. Keep any mismatch that is really printed, and set the document `confidence` to `medium`.
