// .NET adapters. One binary, the first argument picks the library. See bench/PROTOCOL.md.
//   PdfBench <library> <task> <budget_ms> <output> <input>...
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using Docnet.Core;
using Docnet.Core.Models;
using UglyToad.PdfPig;
using UglyToad.PdfPig.DocumentLayoutAnalysis.TextExtractor;
using UglyToad.PdfPig.Writer;
using IText = iText.Kernel.Pdf;
using ITextParser = iText.Kernel.Pdf.Canvas.Parser;
using ITextUtils = iText.Kernel.Utils;
using Sharp = PdfSharp.Pdf;
using SharpIO = PdfSharp.Pdf.IO;

record Outcome(int Pages, string? Text = null);

static class Libs
{
    // --- PdfPig (pure C#) ---
    public static Outcome PigCount(string[] i, string o)
    {
        using var doc = PdfDocument.Open(i[0]);
        return new(doc.NumberOfPages);
    }

    // ContentOrderTextExtractor is the README's way to get readable text from a page.
    public static Outcome PigExtract(string[] i, string o)
    {
        using var doc = PdfDocument.Open(i[0]);
        var parts = doc.GetPages().Select(p => ContentOrderTextExtractor.GetText(p)).ToList();
        return new(parts.Count, string.Join("\f", parts));
    }

    public static Outcome PigMerge(string[] i, string o)
    {
        File.WriteAllBytes(o, PdfMerger.Merge(i));
        using var doc = PdfDocument.Open(o);
        return new(doc.NumberOfPages);
    }

    // --- PDFsharp (pure C#, no text extraction) ---
    public static Outcome SharpCount(string[] i, string o)
    {
        using var doc = SharpIO.PdfReader.Open(i[0], SharpIO.PdfDocumentOpenMode.Import);
        return new(doc.PageCount);
    }

    public static Outcome SharpMerge(string[] i, string o)
    {
        using var outDoc = new Sharp.PdfDocument();
        foreach (var path in i)
        {
            using var src = SharpIO.PdfReader.Open(path, SharpIO.PdfDocumentOpenMode.Import);
            foreach (var page in src.Pages) outDoc.AddPage(page);
        }
        int n = outDoc.PageCount;
        outDoc.Save(o);
        return new(n);
    }

    // --- Docnet.Core (PDFium) ---
    public static Outcome DocnetCount(string[] i, string o)
    {
        using var r = DocLib.Instance.GetDocReader(i[0], new PageDimensions(1.0));
        return new(r.GetPageCount());
    }

    public static Outcome DocnetExtract(string[] i, string o)
    {
        using var r = DocLib.Instance.GetDocReader(i[0], new PageDimensions(1.0));
        int n = r.GetPageCount();
        var parts = new List<string>(n);
        for (int p = 0; p < n; p++)
        {
            using var page = r.GetPageReader(p);
            parts.Add(page.GetText());
        }
        return new(n, string.Join("\f", parts));
    }

    public static Outcome DocnetRender(string[] i, string o)
    {
        using var r = DocLib.Instance.GetDocReader(i[0], new PageDimensions(150.0 / 72.0));
        int n = Math.Min(10, r.GetPageCount());
        for (int p = 0; p < n; p++)
        {
            using var page = r.GetPageReader(p);
            var bytes = page.GetImage();
            if (bytes.Length == 0) throw new InvalidOperationException("empty render");
        }
        return new(n);
    }

    // --- iText for .NET (same library as the Java iText Core) ---
    static IText.PdfDocument ItextOpen(string path)
    {
        var r = new IText.PdfReader(path);
        r.SetUnethicalReading(true); // same flag as the Java adapter, for the owner-locked ISO spec
        return new IText.PdfDocument(r);
    }

    public static Outcome ItextCount(string[] i, string o)
    {
        using var doc = ItextOpen(i[0]);
        return new(doc.GetNumberOfPages());
    }

    public static Outcome ItextExtract(string[] i, string o)
    {
        using var doc = ItextOpen(i[0]);
        int n = doc.GetNumberOfPages();
        var parts = new List<string>(n);
        for (int p = 1; p <= n; p++) parts.Add(ITextParser.PdfTextExtractor.GetTextFromPage(doc.GetPage(p)));
        return new(n, string.Join("\f", parts));
    }

    public static Outcome ItextMerge(string[] i, string o)
    {
        int total;
        using (var dst = new IText.PdfDocument(new IText.PdfWriter(o)))
        {
            var m = new ITextUtils.PdfMerger(dst);
            foreach (var path in i)
            {
                using var src = ItextOpen(path);
                m.Merge(src, 1, src.GetNumberOfPages());
            }
            total = dst.GetNumberOfPages();
        }
        return new(total);
    }
}

static class Program
{
    static readonly Dictionary<string, (string Version, Dictionary<string, Func<string[], string, Outcome>> Tasks)> Registry = new()
    {
        ["pdfpig"] = (Ver(typeof(PdfDocument)), new() { ["count"] = Libs.PigCount, ["extract"] = Libs.PigExtract, ["merge"] = Libs.PigMerge }),
        ["pdfsharp"] = (Ver(typeof(Sharp.PdfDocument)), new() { ["count"] = Libs.SharpCount, ["merge"] = Libs.SharpMerge }),
        ["docnet"] = (Ver(typeof(DocLib)), new() { ["count"] = Libs.DocnetCount, ["extract"] = Libs.DocnetExtract, ["render"] = Libs.DocnetRender }),
        ["itext"] = (Ver(typeof(IText.PdfDocument)), new() { ["count"] = Libs.ItextCount, ["extract"] = Libs.ItextExtract, ["merge"] = Libs.ItextMerge }),
    };

    static string Ver(Type t)
    {
        var a = t.Assembly;
        var info = a.GetCustomAttributes(typeof(System.Reflection.AssemblyInformationalVersionAttribute), false)
            .OfType<System.Reflection.AssemblyInformationalVersionAttribute>().FirstOrDefault()?.InformationalVersion;
        return (info ?? a.GetName().Version?.ToString() ?? "?").Split('+')[0];
    }

    static int Main(string[] args)
    {
        string lib = args[0], task = args[1], output = args[3];
        double budget = double.Parse(args[2], System.Globalization.CultureInfo.InvariantCulture);
        string[] inputs = args[4..];
        var (version, tasks) = Registry[lib];
        if (!tasks.TryGetValue(task, out var fn))
        {
            Console.WriteLine(JsonSerializer.Serialize(new { error = $"unsupported task {task}" }));
            return 3;
        }
        Outcome result;
        double first;
        var times = new List<double>();
        try
        {
            var sw = Stopwatch.StartNew();
            result = fn(inputs, output);
            first = sw.Elapsed.TotalMilliseconds;
            int minIter = first * 3 > budget ? 1 : 3;
            while (times.Count < 20 && (times.Count < minIter || times.Sum() < budget))
            {
                sw.Restart();
                result = fn(inputs, output);
                times.Add(sw.Elapsed.TotalMilliseconds);
            }
            if (task == "extract" && result.Text != null) File.WriteAllText(output, result.Text, new UTF8Encoding(false));
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e);
            var msg = $"{e.GetType().Name}: {e.Message}";
            Console.WriteLine(JsonSerializer.Serialize(new { error = msg[..Math.Min(500, msg.Length)], version }));
            return 1;
        }
        int? chars = result.Text == null ? null : result.Text.EnumerateRunes().Count();
        Console.WriteLine(JsonSerializer.Serialize(new { first_ms = first, times_ms = times, pages = result.Pages, chars, version }));
        return 0;
    }
}
