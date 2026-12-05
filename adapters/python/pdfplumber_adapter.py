from importlib.metadata import version

import pdfplumber

from common import run


def count(inputs, output):
    with pdfplumber.open(inputs[0]) as pdf:
        return {"pages": len(pdf.pages)}


def extract(inputs, output):
    with pdfplumber.open(inputs[0]) as pdf:
        parts = []
        for page in pdf.pages:
            parts.append(page.extract_text() or "")
            page.close()  # drop cached layout objects, as the docs recommend
        return {"pages": len(parts), "text": "\f".join(parts)}


run({"count": count, "extract": extract}, version("pdfplumber"))
