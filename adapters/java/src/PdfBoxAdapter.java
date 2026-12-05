import java.awt.image.BufferedImage;
import java.io.File;
import java.util.List;
import java.util.Map;

import org.apache.pdfbox.Loader;
import org.apache.pdfbox.io.IOUtils;
import org.apache.pdfbox.multipdf.PDFMergerUtility;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.rendering.ImageType;
import org.apache.pdfbox.rendering.PDFRenderer;
import org.apache.pdfbox.text.PDFTextStripper;

public final class PdfBoxAdapter {
    static Harness.Outcome count(List<String> in, String out) throws Exception {
        try (PDDocument doc = Loader.loadPDF(new File(in.get(0)))) {
            return new Harness.Outcome(doc.getNumberOfPages(), null);
        }
    }

    static Harness.Outcome extract(List<String> in, String out) throws Exception {
        try (PDDocument doc = Loader.loadPDF(new File(in.get(0)))) {
            PDFTextStripper s = new PDFTextStripper();
            s.setPageEnd("\f");
            String text = s.getText(doc);
            return new Harness.Outcome(doc.getNumberOfPages(), text);
        }
    }

    static Harness.Outcome render(List<String> in, String out) throws Exception {
        try (PDDocument doc = Loader.loadPDF(new File(in.get(0)))) {
            PDFRenderer r = new PDFRenderer(doc);
            int n = Math.min(10, doc.getNumberOfPages());
            for (int i = 0; i < n; i++) {
                BufferedImage img = r.renderImageWithDPI(i, 150, ImageType.RGB);
                if (img.getWidth() == 0) throw new IllegalStateException("empty render");
            }
            return new Harness.Outcome(n, null);
        }
    }

    static Harness.Outcome merge(List<String> in, String out) throws Exception {
        PDFMergerUtility m = new PDFMergerUtility();
        for (String p : in) m.addSource(new File(p));
        m.setDestinationFileName(out);
        m.mergeDocuments(IOUtils.createMemoryOnlyStreamCache());
        try (PDDocument doc = Loader.loadPDF(new File(out))) {
            return new Harness.Outcome(doc.getNumberOfPages(), null);
        }
    }

    public static void main(String[] args) {
        System.setProperty("org.apache.commons.logging.Log", "org.apache.commons.logging.impl.NoOpLog");
        Harness.run(Map.of(
                "count", PdfBoxAdapter::count,
                "extract", PdfBoxAdapter::extract,
                "render", PdfBoxAdapter::render,
                "merge", PdfBoxAdapter::merge), "3.0.8", args);
    }
}
