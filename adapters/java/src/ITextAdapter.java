import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import com.itextpdf.kernel.pdf.PdfDocument;
import com.itextpdf.kernel.pdf.PdfReader;
import com.itextpdf.kernel.pdf.PdfWriter;
import com.itextpdf.kernel.pdf.canvas.parser.PdfTextExtractor;
import com.itextpdf.kernel.utils.PdfMerger;

public final class ITextAdapter {
    // Unethical reading lets iText open files whose owner password forbids copying
    // (the ISO 32000 spec in the corpus). Every other library here ignores that flag.
    static PdfDocument open(String path) throws Exception {
        PdfReader r = new PdfReader(path);
        r.setUnethicalReading(true);
        return new PdfDocument(r);
    }

    static Harness.Outcome count(List<String> in, String out) throws Exception {
        try (PdfDocument doc = open(in.get(0))) {
            return new Harness.Outcome(doc.getNumberOfPages(), null);
        }
    }

    static Harness.Outcome extract(List<String> in, String out) throws Exception {
        try (PdfDocument doc = open(in.get(0))) {
            int n = doc.getNumberOfPages();
            List<String> parts = new ArrayList<>(n);
            for (int i = 1; i <= n; i++) parts.add(PdfTextExtractor.getTextFromPage(doc.getPage(i)));
            return new Harness.Outcome(n, String.join("\f", parts));
        }
    }

    static Harness.Outcome merge(List<String> in, String out) throws Exception {
        int total;
        try (PdfDocument dst = new PdfDocument(new PdfWriter(out))) {
            PdfMerger m = new PdfMerger(dst);
            for (String p : in) {
                try (PdfDocument src = open(p)) {
                    m.merge(src, 1, src.getNumberOfPages());
                }
            }
            total = dst.getNumberOfPages();
        }
        return new Harness.Outcome(total, null);
    }

    public static void main(String[] args) {
        Harness.run(Map.of(
                "count", ITextAdapter::count,
                "extract", ITextAdapter::extract,
                "merge", ITextAdapter::merge), "9.8.1", args);
    }
}
