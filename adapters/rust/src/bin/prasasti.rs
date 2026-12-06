use pdf_bench_rust::{AnyResult, Outcome, run};
use prasasti::Document;

fn count(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = Document::open(&inputs[0])?;
    Ok(Outcome { pages: doc.page_count(), text: None })
}

// extract_text is the documented default and runs on one thread.
fn extract(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let doc = Document::open(&inputs[0])?;
    let pages = doc.extract_text();
    Ok(Outcome { pages: pages.len(), text: Some(pages.join("\u{c}")) })
}

fn main() {
    run(&[("count", count), ("extract", extract)], prasasti::VERSION);
}
