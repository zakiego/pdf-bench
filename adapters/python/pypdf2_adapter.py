from importlib.metadata import version

from PyPDF2 import PdfMerger, PdfReader

from common import run


# PyPDF2 is the deprecated name of pypdf (frozen at 3.0.1 in 2022). Many
# projects still pin it, so it's here to show what upgrading to pypdf buys.
def count(inputs, output):
    return {"pages": len(PdfReader(inputs[0]).pages)}


def extract(inputs, output):
    reader = PdfReader(inputs[0])
    parts = [page.extract_text() or "" for page in reader.pages]
    return {"pages": len(parts), "text": "\f".join(parts)}


def merge(inputs, output):
    merger = PdfMerger()
    for path in inputs:
        merger.append(path)
    with open(output, "wb") as f:
        merger.write(f)
    n = len(merger.pages)
    merger.close()
    return {"pages": n}


run({"count": count, "extract": extract, "merge": merge}, version("PyPDF2"))
