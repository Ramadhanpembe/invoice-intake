const fs = require('fs'); 
const crypto = require('crypto');

const MODEL = 'claude-haiku-5-5';
const SYSTEM = fs.readFileSync('/files/prompts/system.md', 'utf-8');
const USER = fs.readFileSync('/files/prompts/extract.md', 'utf-8');
const SCHEMA = JSON.parse(fs.readFileSync('/files/schema/invoice.schema.json', 'utf-8'));
const MEDIA_TYPES = { pdf: 'application/pdf', jpg: 'image/jpeg',  jpeg: 'image/jpeg', png: 'image/png' };

const out = [];

for (const [i, item] of $input.all().entries()) {
    const bin = item.binary.data;
    const ext = bin.fileName.split('.').pop().toLowerCase();
    const mediaType = MEDIA_TYPES[ext]
    if (!mediaType) continue;

    const buffer = await this.helpers.getBinaryDataBuffer(i, 'data');
    const source = { type: 'base64', media_type: mediaType, data: buffer.toString('base64') };
    const fileBlock = mediaType === 'application/pdf' ? { type: 'document', source } : { type: 'image', source };

    out.push({
        json: {
            file_name: bin.fileName,
            file_ext: ext,
            sha256: crypto.createHash('sha256').update(buffer).digest('hex'),
            sender: item.json.sender ?? null,
            started_at: Date.now(),
            body: {
                model: MODEL,
                max_tokens: 16000,
                system: SYSTEM,
                output_config: {effort: 'low', format: { type: 'json_schema', schema: SCHEMA }},
                messages: [{ role: 'user', content: [fileBlock, { type: 'text', text: USER }] }],
            },
        },
        binary: item.binary,
    });
}
return out;
