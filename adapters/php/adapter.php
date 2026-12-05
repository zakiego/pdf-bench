<?php
// PHP adapters. The first argument picks the library. See bench/PROTOCOL.md.
//   php adapter.php <library> <task> <budget_ms> <output> <input>...
require __DIR__ . '/vendor/autoload.php';

use Composer\InstalledVersions;

function smalot_parse(string $path)
{
    return (new \Smalot\PdfParser\Parser())->parseFile($path);
}

$libs = [
    'smalot' => [
        'version' => InstalledVersions::getPrettyVersion('smalot/pdfparser'),
        'tasks' => [
            'count' => fn($in, $out) => ['pages' => count(smalot_parse($in[0])->getPages())],
            'extract' => function ($in, $out) {
                $parts = array_map(fn($p) => $p->getText(), smalot_parse($in[0])->getPages());
                return ['pages' => count($parts), 'text' => implode("\f", $parts)];
            },
        ],
    ],
    // FPDI imports pages into FPDF. The free parser reads classic xref tables only.
    'fpdi' => [
        'version' => InstalledVersions::getPrettyVersion('setasign/fpdi'),
        'tasks' => [
            'count' => fn($in, $out) => ['pages' => (new \setasign\Fpdi\Fpdi())->setSourceFile($in[0])],
            'merge' => function ($in, $out) {
                $pdf = new \setasign\Fpdi\Fpdi();
                $total = 0;
                foreach ($in as $path) {
                    $n = $pdf->setSourceFile($path);
                    for ($i = 1; $i <= $n; $i++) {
                        $tpl = $pdf->importPage($i);
                        $size = $pdf->getTemplateSize($tpl);
                        $pdf->AddPage($size['orientation'], [$size['width'], $size['height']]);
                        $pdf->useTemplate($tpl);
                    }
                    $total += $n;
                }
                $pdf->Output('F', $out);
                return ['pages' => $total];
            },
        ],
    ],
];

[$lib, $task, $budget, $output] = array_slice($argv, 1, 4);
$inputs = array_slice($argv, 5);
$budget = (float) $budget;
$spec = $libs[$lib];
$fn = $spec['tasks'][$task] ?? null;
if (!$fn) {
    echo json_encode(['error' => "unsupported task $task"]), "\n";
    exit(3);
}
$ms = fn($t0) => (hrtime(true) - $t0) / 1e6;
try {
    $t0 = hrtime(true);
    $result = $fn($inputs, $output);
    $first = $ms($t0);
    $minIter = $first * 3 > $budget ? 1 : 3;
    $times = [];
    while (count($times) < 20 && (count($times) < $minIter || array_sum($times) < $budget)) {
        $t0 = hrtime(true);
        $result = $fn($inputs, $output);
        $times[] = $ms($t0);
    }
} catch (\Throwable $e) {
    fwrite(STDERR, (string) $e);
    echo json_encode(['error' => substr(get_class($e) . ': ' . $e->getMessage(), 0, 500), 'version' => $spec['version']], JSON_INVALID_UTF8_SUBSTITUTE), "\n";
    exit(1);
}
$text = $result['text'] ?? null;
if ($task === 'extract' && $text !== null) file_put_contents($output, $text);
echo json_encode([
    'first_ms' => $first,
    'times_ms' => $times,
    'pages' => $result['pages'],
    'chars' => $text === null ? null : mb_strlen($text, 'UTF-8'),
    'version' => $spec['version'],
], JSON_INVALID_UTF8_SUBSTITUTE), "\n";
