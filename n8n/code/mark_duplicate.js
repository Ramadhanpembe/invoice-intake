return $input.all().map((item, i) => {
    const req = $('BuildRequest').itemMatching(i).json;
    return {
        json: {
            sha256: req.sha256, file_name: req.file_name, model: null,
            status: 'duplicate', reasons: [`duplicate_of_${item.json.duplicate_of}`],
            data: null, input_tokens: null, output_tokens: null, cost_usd: 0, seconds: 0,
        }
    };
});