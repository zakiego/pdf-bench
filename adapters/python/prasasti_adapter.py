from importlib.metadata import version

import prasasti

from common import run


def count(inputs, output):
    return {"pages": prasasti.Document(inputs[0]).page_count}


def extract(inputs, output):
    # extract_text() defaults to one thread.
    parts = prasasti.Document(inputs[0]).extract_text()
    return {"pages": len(parts), "text": "\f".join(parts)}


run({"count": count, "extract": extract}, version("prasasti"))
