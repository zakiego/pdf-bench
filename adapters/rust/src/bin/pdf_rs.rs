use pdf::file::FileOptions;
use pdf_bench_rust::{AnyResult, Outcome, run};

fn count(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let file = FileOptions::cached().open(&inputs[0])?;
    Ok(Outcome { pages: file.num_pages() as usize, text: None })
}

fn main() {
    run(&[("count", count)], "0.10.0");
}
