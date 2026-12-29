"""Generate synthetic statements and OCR two image variants. No customer data."""

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KEYS = ("gross", "fees", "refunds", "net")


def money(cents):
    return f"{cents // 100}.{cents % 100:02}"


def amounts(k):
    gross = 28043 + (k * 7919) % 92000
    fees = 472 + (k * 281) % 1899
    refunds = 0 if k % 4 == 0 else 113 + (k * 227) % 3300
    return [gross, fees, refunds, gross - fees - refunds]


def statement(k, layout):
    now, past = amounts(k), amounts(k + 21)
    labels = ("Gross sales", "Total fees", "Refunds", "Net payable")
    unit = ("USD", "EUR")[k % 2]

    def row(i, data):
        return f"{labels[i]:<24} {money(data[i]):>10}"

    def block(name, data, order):
        first = data[1] // 3
        result = [name]
        for i in order:
            if i == 1:
                result += [
                    f"  Network fee            {money(first):>10}",
                    f"  Service fee            {money(data[1] - first):>10}",
                ]
            result.append(row(i, data))
        return result

    head = [f"SETTLEMENT {k + 1:03}    All amounts in {unit}"]
    foot = [
        "Reserve (excluded)       " + money(1731 + 237 * k).rjust(10),
        "Settlement copy    Page 1 of 1",
    ]
    current = block("CURRENT PERIOD", now, (0, 1, 2, 3))
    previous = block("PREVIOUS PERIOD", past, (0, 1, 2, 3))
    if layout == "A":
        body = previous + current
    elif layout == "B":
        body = current + previous
    else:
        body = ["                         PREVIOUS    CURRENT"]
        for i in (3, 0, 2, 1):
            if i == 1:
                for label, fn in [
                    ("  Network fee", lambda n: n // 3),
                    ("  Service fee", lambda n: n - n // 3),
                ]:
                    body.append(
                        f"{label:<22} {money(fn(past[i])):>10} {money(fn(now[i])):>10}"
                    )
            body.append(f"{labels[i]:<22} {money(past[i]):>10} {money(now[i]):>10}")
    return {
        "id": f"{layout}{k + 1:02}",
        "text": "\n".join(head + body + foot),
        "gold": dict(zip(KEYS, map(money, now))),
        "previous": dict(zip(KEYS, map(money, past))),
    }


def render(doc, font, dest):
    lines = doc["text"].splitlines()
    img = Image.new("L", (970, 56 + len(lines) * 42), 255)
    pen = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        if pen.textlength(line, font=font) > 914:
            raise ValueError("use a narrower monospaced font")
        pen.text((28, 20 + 42 * i), line, font=font, fill=18, stroke_width=0)

    def degrade(width, blur, sigma):
        rng = np.random.default_rng(7391 + ord(doc["id"][0]) * 100 + int(doc["id"][1:]))
        fax = img.rotate(0.65, resample=Image.Resampling.BILINEAR, fillcolor=255)
        fax = fax.resize(
            (width, round(fax.height * width / fax.width)), Image.Resampling.LANCZOS
        )
        fax = fax.filter(ImageFilter.GaussianBlur(blur))
        pixels = np.asarray(fax).astype(float)
        pixels += rng.normal(0, sigma, pixels.shape)
        return Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).resize(
            img.size, Image.Resampling.BICUBIC
        )

    for view, image in [
        ("print", img),
        ("fax", degrade(360, 0.40, 8)),
        ("hard", degrade(320, 0.48, 12)),
    ]:
        path = dest / f"{doc['id']}-{view}.png"
        image.save(path)
        doc[view] = subprocess.check_output(
            ["tesseract", str(path), "stdout", "-l", "eng", "--psm", "6"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("font", type=Path, help="Path to Courier New Regular")
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    dest = args.destination
    dest.mkdir(exist_ok=False)
    print("Font SHA256", hashlib.sha256(args.font.read_bytes()).hexdigest())

    def create(doc):
        return render(doc, ImageFont.truetype(str(args.font), 32), dest)

    with (
        ThreadPoolExecutor(max_workers=3) as pool,
        (dest / "inputs.jsonl").open("x") as f,
    ):
        for doc in pool.map(
            create, (statement(k, l) for k in range(16) for l in "ABC")
        ):
            print(json.dumps(doc), file=f, flush=True)
