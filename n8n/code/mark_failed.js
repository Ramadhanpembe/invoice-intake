return $input.all().map((item, i) => {
    const req = $('BuildRequest').itemMatching(i).json;
    return {json: {
        sha256: req.sha256, file_name: req.file_name, model: req.body.model,
        status: 'failed', reasons: [
            String(item.json.error?.description || item.json.error?.message || 'http_error').slice(0, 300)],
        data: null, input_tokens: null, output_tokens: null, cost_usd: 0, 
        seconds: (Date.now() - req.started_at) / 1000,
    }};
});
