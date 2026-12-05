use hayro::hayro_interpret::InterpreterSettings;
use hayro::hayro_syntax::Pdf;
use hayro::vello_cpu::color::palette::css::WHITE;
use hayro::{PixmapSettings, RenderCache, RenderSettings, render};
use pdf_bench_rust::{AnyResult, Outcome, run};

fn count(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let pdf = Pdf::new(std::fs::read(&inputs[0])?).map_err(|e| format!("{e:?}"))?;
    Ok(Outcome { pages: pdf.pages().len(), text: None })
}

fn render_task(inputs: &[String], _: &str) -> AnyResult<Outcome> {
    let pdf = Pdf::new(std::fs::read(&inputs[0])?).map_err(|e| format!("{e:?}"))?;
    let cache = RenderCache::new();
    let settings = InterpreterSettings::default();
    let rs = RenderSettings::default();
    let s = 150.0 / 72.0;
    let ps = PixmapSettings { x_scale: s, y_scale: s, bg_color: WHITE };
    let pages = pdf.pages();
    let n = pages.len().min(10);
    for page in pages.iter().take(n) {
        let pix = render(page, &cache, &settings, &rs, &ps);
        assert!(pix.width() > 0);
    }
    Ok(Outcome { pages: n, text: None })
}

fn main() {
    run(&[("count", count), ("render", render_task)], "0.9.0");
}
