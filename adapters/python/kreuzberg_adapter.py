from importlib.metadata import version

from kreuzberg import ExtractionConfig, extract_file_sync

from common import run

# OCR and the result cache are off, so every run parses the file again.
CONFIG = ExtractionConfig(disable_ocr=True, use_cache=False)


def extract(inputs, output):
    result = extract_file_sync(inputs[0], mime_type="application/pdf", config=CONFIG)
    text = result.content
    pages = (result.metadata or {}).get("page_count") if isinstance(result.metadata, dict) else None
    return {"pages": pages, "text": text}


run({"extract": extract}, version("kreuzberg"))
