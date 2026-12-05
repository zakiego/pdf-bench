use pdf_bench_rust::{AnyResult, Outcome, run};

fn extract(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let pages = pdf_extract::extract_text_by_pages(&inputs[0])?;
    Ok(Outcome { pages: pages.len(), text: Some(pages.join("\x0c")) })
}

fn main() {
    run(&[("extract", extract)], "0.12.1");
}
