from importlib.metadata import version

import playa

from common import run


def count(inputs, output):
    with playa.open(inputs[0]) as pdf:
        return {"pages": len(pdf.pages)}


def extract(inputs, output):
    with playa.open(inputs[0]) as pdf:
        parts = [page.extract_text() for page in pdf.pages]
        return {"pages": len(parts), "text": "\f".join(parts)}


run({"count": count, "extract": extract}, version("playa-pdf"))
