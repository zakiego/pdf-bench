from importlib.metadata import version

from extractous import Extractor, PdfOcrStrategy, PdfParserConfig

from common import run

# Extractous wraps Apache Tika (PDFBox) compiled to native code with GraalVM.
EXTRACTOR = Extractor().set_pdf_config(PdfParserConfig().set_ocr_strategy(PdfOcrStrategy.NO_OCR))
EXTRACTOR = EXTRACTOR.set_extract_string_max_length(1 << 30)


def extract(inputs, output):
    text, meta = EXTRACTOR.extract_file_to_string(inputs[0])
    pages = meta.get("xmpTPg:NPages") if isinstance(meta, dict) else None
    if isinstance(pages, list):
        pages = pages[0]
    return {"pages": int(pages) if pages else None, "text": text}


run({"extract": extract}, version("extractous"))
