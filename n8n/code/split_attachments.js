const out = []
for (const [idx, item] of $input.all().entries()) {
    const sender = item.json.from?.value?.[0]?.address ?? null;
    for (const bin of Object.values(item.binary ?? {})) {
        out.push({
            json: { sender, subject: item.json.subject ?? null, message_id: item.json.id },
            binary: { data: bin },
            pairedItem: { item: idx },
        });
    }
}
return out;