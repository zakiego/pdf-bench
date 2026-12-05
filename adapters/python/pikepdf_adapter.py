from importlib.metadata import version

import pikepdf

from common import run


def count(inputs, output):
    with pikepdf.open(inputs[0]) as pdf:
        return {"pages": len(pdf.pages)}


def merge(inputs, output):
    out = pikepdf.new()
    srcs = []
    for path in inputs:
        src = pikepdf.open(path)
        out.pages.extend(src.pages)
        srcs.append(src)
    out.save(output)
    n = len(out.pages)
    out.close()
    for s in srcs:
        s.close()
    return {"pages": n}


run({"count": count, "merge": merge}, version("pikepdf"))
