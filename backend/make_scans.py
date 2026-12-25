"""Turn the text reports into scan-like PDFs: image only, tilted, blurred and noisy."""
import io
import random
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageFilter

DATA = Path(__file__).resolve().parents[1] / "data"


def main(seed=7):
    rng = random.Random(seed)
    noise = np.random.default_rng(seed)
    target = DATA / "scanned"
    target.mkdir(parents=True, exist_ok=True)
    sources = sorted((DATA / "reports").glob("*.pdf"))
    for source in sources:
        with pymupdf.open(source) as doc:
            pix = doc[0].get_pixmap(dpi=150, colorspace="gray")
            size = doc[0].rect
        image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        image = image.rotate(rng.uniform(-1.5, 1.5), resample=Image.BICUBIC, fillcolor=255)
        image = image.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 0.8)))
        pixels = np.asarray(image, dtype=float) + noise.normal(0, 10, (image.height, image.width))
        buffer = io.BytesIO()
        Image.fromarray(pixels.clip(0, 255).astype("uint8")).save(buffer, "JPEG", quality=60)
        with pymupdf.open() as out:
            page = out.new_page(width=size.width, height=size.height)
            page.insert_image(page.rect, stream=buffer.getvalue())
            out.save(target / source.name)
    print(f"Created {len(sources)} scanned reports in {target}")


if __name__ == "__main__":
    main()