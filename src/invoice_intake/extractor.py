import json
import base64
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from .usage_tracker import track_usage


load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schema/invoice.schema.json").read_text())

SYSTEM_PROMPT = (ROOT / "prompts/system.md").read_text()
USER_PROMPT = (ROOT / "prompts/extract.md").read_text()

MODEL = "claude-opus-5-5"
client = anthropic.Anthropic()


@track_usage
def extract(pdf: Path, model: str = MODEL) -> dict:
    pdf_b64 = base64.standard_b64encode(pdf.read_bytes()).decode("utf-8")

    response = client.messages.create(
        model=model,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        output_config={
            "effort": "low",
            "format": {"type": "json_schema", "schema": SCHEMA}
        },
        messages=[
            {
                "role": "user", "content": [
                    {
                        "type": "document", 
                        "source": {
                            "type": "base64", 
                            "media_type": "application/pdf", 
                            "data": pdf_b64,
                        },
                    },
                    {
                        "type": "text", 
                        "text": USER_PROMPT,
                    },
                ]
            }
        ]
    )

    if response.stop_reason == "refusal":
        raise RuntimeError(f"{pdf.name}: Claude declined ({response.stop_details})")
    if response.stop_reason == "max_tokens":
        raise RuntimeError(f"{pdf.name}: reply cut off, raise max tokens")

    text = next((block.text for block in response.content if block.type == "text"), None)
    if not text:
        raise RuntimeError(f"{pdf.name}: no text block in the reply")

    return {
        "model": model,
        "file": pdf.name,
        "usage": response.usage,
        "data": json.loads(text),
    }  
