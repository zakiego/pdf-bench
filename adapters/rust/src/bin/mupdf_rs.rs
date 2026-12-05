use mupdf::pdf::{InsertPdfOptions, PdfDocument};
use mupdf::{Colorspace, Document, Matrix, TextPageFlags};
use pdf_bench_rust::{AnyResult, Outcome, run};

fn count(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = Document::open(&inputs[0])?;
    Ok(Outcome { pages: doc.page_count()? as usize, text: None })
}

fn extract(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = Document::open(&inputs[0])?;
    let n = doc.page_count()?;
    let mut parts = Vec::with_capacity(n as usize);
    for i in 0..n {
        let page = doc.load_page(i)?;
        parts.push(page.to_text_page(TextPageFlags::empty())?.to_text()?);
    }
    Ok(Outcome { pages: n as usize, text: Some(parts.join("\x0c")) })
}

fn render(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = Document::open(&inputs[0])?;
    let n = doc.page_count()?.min(10);
    let s = 150.0 / 72.0;
    let m = Matrix::new_scale(s, s);
    for i in 0..n {
        let pix = doc.load_page(i)?.to_pixmap(&m, &Colorspace::device_rgb(), false, true)?;
        assert!(pix.width() > 0);
    }
    Ok(Outcome { pages: n as usize, text: None })
}

fn merge(inputs: &[String], output: &str) -> AnyResult<Outcome> {
    let mut out = PdfDocument::new();
    let mut total = 0;
    for path in inputs {
        let src = PdfDocument::open(path)?;
        total += out.insert_pdf(&src, InsertPdfOptions::default())?.page_count;
    }
    out.save(output)?;
    Ok(Outcome { pages: total, text: None })
}

fn main() {
    run(&[("count", count), ("extract", extract), ("render", render), ("merge", merge)], "0.8.0");
}
