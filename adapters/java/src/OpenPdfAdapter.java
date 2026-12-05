import java.io.FileOutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import org.openpdf.text.Document;
import org.openpdf.text.pdf.PdfCopy;
import org.openpdf.text.pdf.PdfReader;
import org.openpdf.text.pdf.parser.PdfTextExtractor;

public final class OpenPdfAdapter {
    static Harness.Outcome count(List<String> in, String out) throws Exception {
        PdfReader r = new PdfReader(in.get(0));
        int n = r.getNumberOfPages();
        r.close();
        return new Harness.Outcome(n, null);
    }

    static Harness.Outcome extract(List<String> in, String out) throws Exception {
        PdfReader r = new PdfReader(in.get(0));
        PdfTextExtractor x = new PdfTextExtractor(r);
        int n = r.getNumberOfPages();
        List<String> parts = new ArrayList<>(n);
        for (int i = 1; i <= n; i++) parts.add(x.getTextFromPage(i));
        r.close();
        return new Harness.Outcome(n, String.join("\f", parts));
    }

    static Harness.Outcome merge(List<String> in, String out) throws Exception {
        Document doc = new Document();
        int total = 0;
        try (FileOutputStream fos = new FileOutputStream(out)) {
            PdfCopy copy = new PdfCopy(doc, fos);
            doc.open();
            for (String p : in) {
                PdfReader r = new PdfReader(p);
                int n = r.getNumberOfPages();
                for (int i = 1; i <= n; i++) copy.addPage(copy.getImportedPage(r, i));
                copy.freeReader(r);
                r.close();
                total += n;
            }
            doc.close();
        }
        return new Harness.Outcome(total, null);
    }

    public static void main(String[] args) {
        Harness.run(Map.of(
                "count", OpenPdfAdapter::count,
                "extract", OpenPdfAdapter::extract,
                "merge", OpenPdfAdapter::merge), "3.0.7", args);
    }
}
