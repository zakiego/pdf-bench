// Shared harness glue for the Java adapters. See bench/PROTOCOL.md.
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

public final class Harness {
    public record Outcome(int pages, String text) {}

    @FunctionalInterface
    public interface Task {
        Outcome run(List<String> inputs, String output) throws Exception;
    }

    private static final int MAX_ITER = 20;

    private static String esc(String s) {
        StringBuilder b = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            switch (c) {
                case '"' -> b.append("\\\"");
                case '\\' -> b.append("\\\\");
                case '\n' -> b.append("\\n");
                case '\r' -> b.append("\\r");
                case '\t' -> b.append("\\t");
                default -> {
                    if (c < 0x20) b.append(String.format("\\u%04x", (int) c));
                    else b.append(c);
                }
            }
        }
        return b.append('"').toString();
    }

    public static void run(Map<String, Task> tasks, String version, String[] args) {
        String task = args[0];
        double budget = Double.parseDouble(args[1]);
        String output = args[2];
        List<String> inputs = Arrays.asList(args).subList(3, args.length);
        Task fn = tasks.get(task);
        if (fn == null) {
            System.out.println("{\"error\":\"unsupported task " + task + "\"}");
            System.exit(3);
        }
        Outcome result;
        double first;
        List<Double> times = new ArrayList<>();
        try {
            long t0 = System.nanoTime();
            result = fn.run(inputs, output);
            first = (System.nanoTime() - t0) / 1e6;
            int minIter = first * 3 > budget ? 1 : 3;
            double sum = 0;
            while (times.size() < MAX_ITER && (times.size() < minIter || sum < budget)) {
                t0 = System.nanoTime();
                result = fn.run(inputs, output);
                double ms = (System.nanoTime() - t0) / 1e6;
                times.add(ms);
                sum += ms;
            }
            if (task.equals("extract") && result.text() != null) {
                Files.writeString(Path.of(output), result.text(), StandardCharsets.UTF_8);
            }
        } catch (Throwable e) {
            e.printStackTrace();
            String msg = e.getClass().getSimpleName() + ": " + e.getMessage();
            if (msg.length() > 500) msg = msg.substring(0, 500);
            System.out.println("{\"error\":" + esc(msg) + ",\"version\":" + esc(version) + "}");
            System.exit(1);
            return;
        }
        StringBuilder t = new StringBuilder("[");
        for (int i = 0; i < times.size(); i++) t.append(i == 0 ? "" : ",").append(times.get(i));
        t.append("]");
        String chars = result.text() == null ? "null" : String.valueOf(result.text().codePointCount(0, result.text().length()));
        System.out.println("{\"first_ms\":" + first + ",\"times_ms\":" + t + ",\"pages\":" + result.pages()
                + ",\"chars\":" + chars + ",\"version\":" + esc(version) + "}");
        System.exit(0);
    }
}
