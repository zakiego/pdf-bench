from importlib.metadata import version

import pymupdf
import pymupdf4llm

from common import run


def extract(inputs, output):
    with pymupdf.open(inputs[0]) as doc:
        text = pymupdf4llm.to_markdown(doc, show_progress=False, use_ocr=False)
        return {"pages": doc.page_count, "text": text}


run({"extract": extract}, version("pymupdf4llm"))
