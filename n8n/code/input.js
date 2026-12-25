return $input.all().map(item => {
    const src = item.json.body ?? item.json;
    return { json: { id: String(src.id ?? src.document_id), data: src.data } };
});
