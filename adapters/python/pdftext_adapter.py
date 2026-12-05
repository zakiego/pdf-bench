from importlib.metadata import version

from pdftext.extraction import paginated_plain_text_output

from common import run


def extract(inputs, output):
    pages = paginated_plain_text_output(inputs[0], sort=False, hyphens=False, workers=1)
    return {"pages": len(pages), "text": "\f".join(pages)}


run({"extract": extract}, version("pdftext"))
