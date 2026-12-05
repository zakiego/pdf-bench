use std::sync::OnceLock;

use pdf_bench_rust::{AnyResult, Outcome, run};
use pdfium_render::prelude::*;

fn pdfium() -> &'static Pdfium {
    static P: OnceLock<Pdfium> = OnceLock::new();
    P.get_or_init(|| {
        let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../../vendor/pdfium/lib/");
        Pdfium::new(Pdfium::bind_to_library(Pdfium::pdfium_platform_library_name_at_path(dir)).unwrap())
    })
}

fn count(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = pdfium().load_pdf_from_file(&inputs[0], None)?;
    Ok(Outcome { pages: doc.pages().len() as usize, text: None })
}

fn extract(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = pdfium().load_pdf_from_file(&inputs[0], None)?;
    let mut parts = Vec::new();
    for page in doc.pages().iter() {
        parts.push(page.text()?.all());
    }
    Ok(Outcome { pages: parts.len(), text: Some(parts.join("\x0c")) })
}

fn render(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = pdfium().load_pdf_from_file(&inputs[0], None)?;
    let cfg = PdfRenderConfig::new().scale_page_by_factor(150.0 / 72.0);
    let n = (doc.pages().len() as usize).min(10);
    for i in 0..n {
        let page = doc.pages().get(i as _)?;
        let bmp = page.render_with_config(&cfg)?;
        assert!(bmp.width() > 0);
    }
    Ok(Outcome { pages: n, text: None })
}

fn merge(inputs: &[String], output: &str) -> AnyResult<Outcome> {
    let mut out = pdfium().create_new_pdf()?;
    for path in inputs {
        let src = pdfium().load_pdf_from_file(path, None)?;
        out.pages_mut().append(&src)?;
    }
    out.save_to_file(output)?;
    Ok(Outcome { pages: out.pages().len() as usize, text: None })
}

fn main() {
    run(&[("count", count), ("extract", extract), ("render", render), ("merge", merge)], "0.9.6");
}
