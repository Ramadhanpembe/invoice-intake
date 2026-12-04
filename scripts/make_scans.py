import json
import random
from io import BytesIO
from pathlib import Path

import click
import pymupdf
from PIL import Image, ImageEnhance, ImageFilter


ROOT = Path(__file__).resolve().parents[1]

print(ROOT)
DOCS = ROOT / "data/docs"
TRUTH = ROOT / "data/truth"

# Use the single-page docs only
SOURCES = [
    "inv_001", "inv_002", "inv_004", "inv_011", "hard_002",
    "hard_003", "hard_004", "hard_005", "hard_006", "hard_007",
]

LEVELS = {
    "light": dict(angle=1.0, shrink=1.0, blur=0.4, contrast=0.90, noise=0.05, quality=60),
    "medium": dict(angle=2.0, shrink=1.5, blur=0.9, contrast=0.75, noise=0.12, quality=35),
    "heavy": dict(angle=3.5, shrink=2.2, blur=1.4, contrast=0.60, noise=0.2, quality=20),
}


def render(pdf: Path, dpi: int = 130) -> Image.Image:
    with pymupdf.open(pdf) as doc:
        pix = doc[0].get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def degrade(img: Image.Image, rng: random.Random, angle: float, shrink: float,
            blur: float, contrast: float, noise: float, quality: int
        ) -> bytes:
    tilt = rng.choice([-1, 1]) * rng.uniform(angle / 2, angle)
    img = img.rotate(tilt, expand=True, resample=Image.BICUBIC, fillcolor=(230, 230, 225))

    if shrink > 1:
        w, h = img.size
        img = img.resize((int(w / shrink), int(h / shrink))).resize((w, h))

    img = img.filter(ImageFilter.GaussianBlur(blur))
    img = ImageEnhance.Contrast(img).enhance(contrast)

    grain = Image.effect_noise(img.size, 64).convert("RGB")
    img = Image.blend(img, grain, noise)

    buf = BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return buf.getvalue()



@click.command()
@click.option("-s", "--seed", type=int, default=300, help="Seed for the random tilt")
def main(seed: int) -> None:
    rng = random.Random(seed)
    n = 0
    for level, params in LEVELS.items():
        for src in SOURCES:
            n += 1
            name = f"scan_{n:03d}"

            image = degrade(render(DOCS / f"{src}.pdf"), rng, **params)
            (DOCS / f"{name}.jpg").write_bytes(image)

            truth = json.loads((TRUTH / f"{src}.json").read_text())
            meta = truth["_meta"]

            meta.setdefault("expected_checks", ["total_mismatch"] if meta["total_is_wrong"] else [])
            meta["source_variant"] = meta.get("variant", "clean")
            meta.update(file=f"{name}.jpg", source=f"{src}.pdf", variant=f"scan_{level}")
            (TRUTH / f"{name}.json").write_text(json.dumps(truth, indent=4))

            click.echo(f"{name}.jpg <- {src}.pdf ({level})")



if __name__ == "__main__":
    main()
