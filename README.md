# CueSeam

**0.651.0** · Try `--insert-ms 800 --insert-pad-ms 120 --stay-in-shot`. Leave 120 ms on each side, including at the timeline edges. A title cannot cross a cut between retained ranges. This uses the supplied edit list and does not detect camera changes.

**0.650.0** · Use `--insert-ms 800` to place an 800 ms title on the edited timeline. Each pair in insert_slots.starts_ms is an inclusive range of start times in milliseconds. Touching a caption boundary is allowed. Empty ranges mean no slot fits. Audio and scene cuts are not checked.

**Review subtitle edits before you export a multi-cut video.** Keep selected pieces of one source in order. See which captions were removed, shortened or repeated across a jump. Write an SRT on the new timeline without touching the video.

## Two cuts, one sentence

From this folder with Python 3.10+ (standard library only)

    python cueseam.py examples/interview.srt examples/keep.json --out review.srt

The 4.1-second output contains four cues. Source cue 2 loses 1,900 ms. Its full text appears in two adjacent fragments of 800 and 300 ms. The JSON on stdout flags that second fragment for review. It suggests moving the out point to 1,000 ms and the next in point to 4,000 ms. That removes the sentence. Only an editor can decide if this makes sense.

## Contract

* Ordered, non-overlapping integer millisecond ranges in a JSON array, e.g. `[[0,1800],[3700,6000]]`. Start included, end excluded. Touching ranges coalesce. Use actual source cuts after keyframe adjustment.
* UTF-8 SRT with optional BOM and numeric IDs. Timestamps require hours and milliseconds. Plain and multiline text may contain arrows such as A --> B. A timestamp followed by an arrow at the start of a text line is treated as a missing cue separator. No position settings, speed changes or reordered edits. Cue numbers in JSON are 1-based source positions.
* The plan is advisory. The output SRT, events and top-level duration always describe the original input cuts. The tool does not inspect media, audio, frame rate or keyframes. A source duration may be supplied explicitly. A proposed cut can extend past the media or remove a caption. Review every change.
* `--minimum 500` flags shorter output fragments. `--check` returns 1 for empty output, splits, clips or short cues. Fully removed cues alone are expected. Exit 2 signals invalid input or I/O failure, 0 otherwise. The requested file is written even on a review finding and must not exist. Report JSON omits subtitle text.

## Joint boundary review (0.4.0)

    python cueseam.py examples/interview.srt examples/keep.json --max-shift 300

The example keeps the first cut unresolved and moves the second in point to 4,000 ms in the proposal. The proposed timeline is 300 ms shorter. The default has no shift cap. A zero cap locks every edge.

Read `plan.keep_ms` as a complete candidate timeline. A null `suggested_ms` on an affected edge means it stays put for manual review. `plan.unresolved` counts those edges, `total_shift_ms` sums absolute movement and `duration_delta_ms` is the signed change to retained time. Edge numbers refer to coalesced intervals. Only review the whole plan together. The proposed ranges can be saved as a new keep file for a second audit after reviewing the media.

Inside a connected band of overlapping captions the candidates are the two outer boundaries and the original point. A shared endpoint is safe when captions touch without overlapping. Clean points never move. Dynamic programming first minimizes unresolved edges, then total movement across the selected candidates. Ties prefer earlier times going backwards from the last edge. Every retained range and every internal gap remains at least one millisecond long. No minimum frame count or guarantee of speech safety is implied.

The boundary search uses a forward scan and at most three states per edge. Projection skips disjoint ranges and sorts the resulting fragments. Extremely dense overlap can still generate a large number of fragments. Run `python benchmark.py` for three in-memory trials each at 1,000 and 50,000 captions and ranges.

## Protect edit lengths (0.5.0)

    python cueseam.py examples/interview.srt examples/keep.json --min-keep 1800 --min-gap 1900

The proposed first range stays at [0,1800) and the second becomes [4000,6000). The first out point needs review. Both options take positive integers in ms, defaulting to 1. After touching ranges merge, each retained piece and each internal cut must preserve at least the smaller of its original length and its respective threshold. A 60 ms gap under a 100 ms setting can grow but cannot shrink. These settings protect lengths, not the identity of the frames. Use `--max-shift` to bound motion too. The separate `--minimum` flag only classifies caption fragments.

In Python use `audit(cues, ranges, min_keep=1800, min_gap=1900)` or pass the same keywords to `joint_plan`. The audit also accepts a one-shot cue iterator and materializes it once.

## A cut through a lesson (0.6.1)

    python cueseam.py examples/lesson.srt examples/lesson.json --max-shift 150 --check

Only the second caption loses time. The proposal moves its in point from 1,900 ms to 1,800 ms. This restores 100 ms of speech timing on paper. The current edit still returns 1. Repeat with `--min-gap 850` and the resulting 800 ms gap is too small, so that edge stays unresolved. Review the source before adopting a plan.

The planner now walks sorted bands once and skips decisions when there is only one path into a safe endpoint. Remaining choices use the same priority order.

## Portable CLI

    python cueseam.py examples/interview.srt examples/keep.json --report review.json --out draft.srt

SRT input defaults to UTF-8 with an optional BOM. Use `--srt-encoding cp1254` for Turkish Windows text or `--srt-encoding utf-16` for BOM-marked UTF-16. The keep file stays UTF-8. SRT output is UTF-8 without a BOM, using LF line endings. Report and SRT paths must be different and new. Both names are reserved before writing, with cleanup on handled write failures. A crash can still leave partial files.

Run `python cueseam.py --version` to identify a source copy. After installation, `cueseam --version` and `python -m cueseam --version` should agree. Spell long options in full. Use quotes around paths with spaces. A new `--report FILE` receives UTF-8 JSON with LF endings and no BOM. Omit it or use `--report -` for standard output. Reports are produced on exit 0 or 1. An existing output, missing directory, invalid input or invalid option exits 2 with diagnostics on stderr.

## Known source duration (0.7.0)

    python cueseam.py examples/lesson.srt examples/lesson.json --source-duration 5000 --check

Supply the source's actual length in milliseconds. The input keep ranges must end within that length. Suggestions beyond it are discarded, including a caption's end if that end exceeds the media length. Other constraints still apply. When no safe candidate remains, the edge stays unresolved. Subtitle cues may extend beyond the source (e.g. stale timestamps); this option does not clip or repair those cues. It does not inspect media automatically. In Python, pass `source_duration=5000` to audit or joint_plan.

## Related work

[LosslessCut discussion 3277](https://github.com/mifi/lossless-cut/discussions/3277) illustrates one contiguous clip. [Subtimer](https://github.com/soplinger/subtimer) focuses on subtitle quality checks. CueSeam tracks one source cue across several retained pieces and explains the resulting fragments.

## Development

Python 3.10 or newer. No runtime dependencies. Run `python -m unittest -v` here. Use `python -m pip install .` for a local installation. Offline, install the matching wheel with pip --no-index. Reproduce issues with tiny synthetic examples, include the Python version and expected output, and add a regression test before changing behavior.

## 0.8.0

Use `--max-shift 300 --check-plan-loss` to compare proposed and original keeps.
`plan_impact` lists changed source cue numbers (1-based) with before_ms and after_ms,
summing fragments separately per cue. Exit 1 if any cue loses visible time, even if
another gains more. Equal-duration timing changes are omitted. --out still uses original keeps.

## 0.9.0

Add `--max-cps 20` to flag output fragments above 20 characters per second.
The JSON field fast_fragments lists source and output ordinals (1-based), character
count, duration and whether the original cue passed. Exit 1 on any violation.
Counts Unicode code points including spaces and markup, excluding line breaks.
The positive integer threshold is inclusive. Applies to exported timing, not suggestions.

## Release checks

Optional inclusive nonnegative limits. Exit 1 on excess. JSON violations only lists failures. Output numbers are 1-based. Text counts include markup.

- 0.10.0 · `--max-lines 2` · Parça başına satır sayısı.

- 0.11.0 · `--max-columns 4` · En uzun satırdaki Unicode kod noktası sayısı.

- 0.12.0 · `--max-duration-ms 1000` · Tek çıktı parçasının süresi (ms).

- 0.13.0 · `--max-overlap-ms 500` · Önceki parçaların kapladığı kesintisiz başlangıç süresi (ms).

- 0.14.0 · `--max-removed 1` · Tamamen silinen kaynak altyazı sayısı.

- 0.15.0 · `--max-output 3` · Dışa aktarılan toplam parça sayısı.

- 0.16.0 · `--max-fragments 2` · Aynı kaynak altyazıdan çıkan parça sayısı.

- 0.17.0 · `--max-lost-ms 2000` · Kaynak altyazı başına kayıp (ms), tamamen silinenler dahil.

- 0.18.0 · `--max-shift-total 10000` · Önerinin tüm kesim uçlarında toplam hareketi (ms).

- 0.19.0 · `--max-drift-ms 10000` · Önerilen çıktı süresindeki mutlak değişim (ms).

- 0.20.0 · `--coverage` Measure output time with and without subtitles. Overlaps count once. Includes leading and trailing gaps.

- 0.21.0 · `--top-gaps` List N longest empty output spans in milliseconds. Earlier starts win ties.

- 0.22.0 · `--seams` Trace source cue numbers touching each join on the exported timeline. Continuing cues touch both sides. Adjacent keeps merge.

## 0.23.0

Use `--vtt output.vtt` instead of --out for UTF-8 WebVTT on the retained timeline.
Text is literal. Tags and entities are escaped, not converted to styles.
Existing files are protected. JSON still goes to stdout or --report.

## 0.24.0

Map each exported fragment to its original source interval with `--source-map`.
Source cue, output and merged keep numbers start at 1. Millisecond intervals are
half-open. The report omits dialogue and follows the actual export, not proposed edits.

- 0.25.0 · `--durations` Summarize fragment durations in milliseconds. Çıktı parçalarının en kısa, ortanca ve en uzun sürelerini verir. Boş çıktıda değerler null olur.

- 0.26.0 · `--top-cps` Rank N output fragments by characters per second. Eşit hızlarda önceki parça öne gelir. Satır sonları hariç biçim etiketleri dahil sayılır.

- 0.27.0 · `--concurrency` Measure maximum simultaneous subtitles and time with overlap. Aynı anda görünen en yüksek altyazı sayısını ve en az iki parçanın birlikte göründüğü toplam süreyi verir. Bitişik parçalar çakışmaz.

- 0.28.0 · `--compact` Write JSON on one line without indentation. Veriler ve çıkış kodu değişmeden tek satır JSON yazılır. Dosya ve standart çıktı desteklenir.

- 0.29.0 · `--summary` Replace detailed JSON with counts and exit code. Altyazı ve bayrak sayılarını süre ile birlikte verir.

- 0.30.0 · `--envelope` Wrap the report in a versioned object for CI. Araç adı, sürüm, şema, çıktı türü ve çıkış kodu eklenir. Girdi hataları kod 2 ile standart hata kanalında kalır.

## Metrics

Repeat --metric NAME for multiple values. Empty samples yield null. Metrics remain available in summary mode. Output counts include repeated fragments and markup.

- `--metric mean_characters` · Çıktı parçası başına karakter · aritmetik ortalama

- `--metric mean_words` · Parça başına boşlukla ayrılmış sözcük · aritmetik ortalama

- `--metric mean_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms) · aritmetik ortalama

- `--metric mean_keep_ms` · Birleşik koruma aralığı süresi (ms) · aritmetik ortalama

- `--metric mean_cut_ms` · İki koruma arası çıkarılan süre (ms) · aritmetik ortalama

- `--metric mean_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil · aritmetik ortalama

- `--metric mean_fragments` · Kaynak altyazı başına çıktı sayısı · aritmetik ortalama

- `--metric mean_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms) · aritmetik ortalama

- `--metric mean_visible_ms` · Kaynak altyazı başına korunan süre (ms) · aritmetik ortalama

- `--metric mean_line_chars` · Çıktıdaki her satırın karakter sayısı · aritmetik ortalama

- `--metric median_characters` · Çıktı parçası başına karakter · ortanca

- `--metric median_words` · Parça başına boşlukla ayrılmış sözcük · ortanca

- `--metric median_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms) · ortanca

- `--metric median_keep_ms` · Birleşik koruma aralığı süresi (ms) · ortanca

- `--metric median_cut_ms` · İki koruma arası çıkarılan süre (ms) · ortanca

- `--metric median_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil · ortanca

- `--metric median_fragments` · Kaynak altyazı başına çıktı sayısı · ortanca

- `--metric median_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms) · ortanca

- `--metric median_visible_ms` · Kaynak altyazı başına korunan süre (ms) · ortanca

- `--metric median_line_chars` · Çıktıdaki her satırın karakter sayısı · ortanca

- `--metric p90_characters` · Çıktı parçası başına karakter · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_words` · Parça başına boşlukla ayrılmış sözcük · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms) · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_keep_ms` · Birleşik koruma aralığı süresi (ms) · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_cut_ms` · İki koruma arası çıkarılan süre (ms) · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_fragments` · Kaynak altyazı başına çıktı sayısı · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms) · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_visible_ms` · Kaynak altyazı başına korunan süre (ms) · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_line_chars` · Çıktıdaki her satırın karakter sayısı · 90. yüzdelik (en yakın üst sıra)

- `--metric range_characters` · Çıktı parçası başına karakter · en büyük ile en küçük arasındaki fark

- `--metric range_words` · Parça başına boşlukla ayrılmış sözcük · en büyük ile en küçük arasındaki fark

- `--metric range_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms) · en büyük ile en küçük arasındaki fark

- `--metric range_keep_ms` · Birleşik koruma aralığı süresi (ms) · en büyük ile en küçük arasındaki fark

- `--metric range_cut_ms` · İki koruma arası çıkarılan süre (ms) · en büyük ile en küçük arasındaki fark

- `--metric range_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil · en büyük ile en küçük arasındaki fark

- `--metric range_fragments` · Kaynak altyazı başına çıktı sayısı · en büyük ile en küçük arasındaki fark

- `--metric range_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms) · en büyük ile en küçük arasındaki fark

- `--metric range_visible_ms` · Kaynak altyazı başına korunan süre (ms) · en büyük ile en küçük arasındaki fark

- `--metric range_line_chars` · Çıktıdaki her satırın karakter sayısı · en büyük ile en küçük arasındaki fark

## Optional audits

Repeat --audit NAME or select --audit all. Matches exit 1 and show at most ten locations per rule. Summary omits examples. Heuristics can flag intentional data. Checks parsed source cues including removed cues.

- `--audit double-space` · Art arda iki ASCII boşluğu

- `--audit tab` · Sekme karakteri

- `--audit nbsp` · Bölünemez boşluk

- `--audit zero-width` · Sıfır genişlikli boşluk

- `--audit replacement` · Kod çözme sırasında oluşabilen U+FFFD

- `--audit embedded-bom` · Metin içindeki U+FEFF

- `--audit non-nfc` · Kanonik NFC biçiminde olmayan metin

- `--audit bidi` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- `--audit soft-hyphen` · Görünmez heceleme işareti

- `--audit controls` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- `--audit line-indent` · Boşlukla başlayan satır

- `--audit line-tail` · Boşlukla biten satır

- `--audit duplicate-line` · Ardışık aynı satırlar

- `--audit three-lines` · İkiden fazla metin satırı

- `--audit arrow` · Diyalog içinde zaman oku

- `--audit html-tag` · Görünür olabilecek HTML biçim etiketi

- `--audit ass-tag` · ASS biçimlendirme bloğu

- `--audit entity` · Kodlanmış HTML özel karakteri

- `--audit punctuation-only` · Harf veya rakam içermeyen parça

- `--audit unbalanced` · Eşleşmeyen parantez sayıları

- `--audit timestamp-text` · Diyalog içinde milisaniyeli zaman kodu

- `--audit literal-break` · Yazı olarak kalan ters eğik çizgi ve n

- `--audit space-before-stop` · Virgül veya cümle sonu işaretinden önce boşluk

- `--audit repeat-punctuation` · En az üç soru veya ünlem işareti

- `--audit empty-brackets` · İçi boş ayraçlar

- `--audit index-line` · Çok satırlı metinde tek başına duran sayı

- `--audit vtt-header` · Diyalog içinde WEBVTT başlığı

- `--audit markup-break` · Metinde kalan HTML satır sonu

- `--audit quote-pair` · Tek sayıda düz çift tırnak

- `--audit speaker-only` · Tek satırda yalnızca konuşmacı etiketi

- `--audit dash-only` · Tek başına konuşma çizgisi

- `--audit repeat-word` · Arka arkaya yinelenen sözcük

- 0.103.0 · `--explain` · Art arda iki ASCII boşluğu

- 0.104.0 · `--explain` · Sekme karakteri

- 0.105.0 · `--explain` · Bölünemez boşluk

- 0.106.0 · `--explain` · Sıfır genişlikli boşluk

- 0.107.0 · `--explain` · Kod çözme sırasında oluşabilen U+FFFD

- 0.108.0 · `--explain` · Metin içindeki U+FEFF

- 0.109.0 · `--explain` · Kanonik NFC biçiminde olmayan metin

- 0.110.0 · `--explain` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- 0.111.0 · `--explain` · Görünmez heceleme işareti

- 0.112.0 · `--explain` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- 0.113.0 · `--explain` · Boşlukla başlayan satır

- 0.114.0 · `--explain` · Boşlukla biten satır

- 0.115.0 · `--explain` · Ardışık aynı satırlar

- 0.116.0 · `--explain` · İkiden fazla metin satırı

- 0.117.0 · `--explain` · Diyalog içinde zaman oku

- 0.118.0 · `--explain` · Görünür olabilecek HTML biçim etiketi

- 0.119.0 · `--explain` · ASS biçimlendirme bloğu

- 0.120.0 · `--explain` · Kodlanmış HTML özel karakteri

- 0.121.0 · `--explain` · Harf veya rakam içermeyen parça

- 0.122.0 · `--explain` · Eşleşmeyen parantez sayıları

- 0.123.0 · `--explain` · Diyalog içinde milisaniyeli zaman kodu

- 0.124.0 · `--explain` · Yazı olarak kalan ters eğik çizgi ve n

- 0.125.0 · `--explain` · Virgül veya cümle sonu işaretinden önce boşluk

- 0.126.0 · `--explain` · En az üç soru veya ünlem işareti

- 0.127.0 · `--explain` · İçi boş ayraçlar

- 0.128.0 · `--explain` · Çok satırlı metinde tek başına duran sayı

- 0.129.0 · `--explain` · Diyalog içinde WEBVTT başlığı

- 0.130.0 · `--explain` · Metinde kalan HTML satır sonu

- 0.131.0 · `--explain` · Tek sayıda düz çift tırnak

- 0.132.0 · `--explain` · Tek satırda yalnızca konuşmacı etiketi

- 0.133.0 · `--explain` · Tek başına konuşma çizgisi

- 0.134.0 · `--explain` · Arka arkaya yinelenen sözcük

- 0.135.0 · `--positions` · Art arda iki ASCII boşluğu

- 0.136.0 · `--positions` · Sekme karakteri

- 0.137.0 · `--positions` · Bölünemez boşluk

- 0.138.0 · `--positions` · Sıfır genişlikli boşluk

- 0.139.0 · `--positions` · Kod çözme sırasında oluşabilen U+FFFD

- 0.140.0 · `--positions` · Metin içindeki U+FEFF

- 0.141.0 · `--positions` · Kanonik NFC biçiminde olmayan metin

- 0.142.0 · `--positions` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- 0.143.0 · `--positions` · Görünmez heceleme işareti

- 0.144.0 · `--positions` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- 0.145.0 · `--positions` · Boşlukla başlayan satır

- 0.146.0 · `--positions` · Boşlukla biten satır

- 0.147.0 · `--positions` · Ardışık aynı satırlar

- 0.148.0 · `--positions` · İkiden fazla metin satırı

- 0.149.0 · `--positions` · Diyalog içinde zaman oku

- 0.150.0 · `--positions` · Görünür olabilecek HTML biçim etiketi

- 0.151.0 · `--positions` · ASS biçimlendirme bloğu

- 0.152.0 · `--positions` · Kodlanmış HTML özel karakteri

- 0.153.0 · `--positions` · Harf veya rakam içermeyen parça

- 0.154.0 · `--positions` · Eşleşmeyen parantez sayıları

- 0.155.0 · `--positions` · Diyalog içinde milisaniyeli zaman kodu

- 0.156.0 · `--positions` · Yazı olarak kalan ters eğik çizgi ve n

- 0.157.0 · `--positions` · Virgül veya cümle sonu işaretinden önce boşluk

- 0.158.0 · `--positions` · En az üç soru veya ünlem işareti

- 0.159.0 · `--positions` · İçi boş ayraçlar

- 0.160.0 · `--positions` · Çok satırlı metinde tek başına duran sayı

- 0.161.0 · `--positions` · Diyalog içinde WEBVTT başlığı

- 0.162.0 · `--positions` · Metinde kalan HTML satır sonu

- 0.163.0 · `--positions` · Tek sayıda düz çift tırnak

- 0.164.0 · `--positions` · Tek satırda yalnızca konuşmacı etiketi

- 0.165.0 · `--positions` · Tek başına konuşma çizgisi

- 0.166.0 · `--positions` · Arka arkaya yinelenen sözcük

- 0.167.0 · `--example` · Art arda iki ASCII boşluğu

- 0.168.0 · `--example` · Sekme karakteri

- 0.169.0 · `--example` · Bölünemez boşluk

- 0.170.0 · `--example` · Sıfır genişlikli boşluk

- 0.171.0 · `--example` · Kod çözme sırasında oluşabilen U+FFFD

- 0.172.0 · `--example` · Metin içindeki U+FEFF

- 0.173.0 · `--example` · Kanonik NFC biçiminde olmayan metin

- 0.174.0 · `--example` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- 0.175.0 · `--example` · Görünmez heceleme işareti

- 0.176.0 · `--example` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- 0.177.0 · `--example` · Boşlukla başlayan satır

- 0.178.0 · `--example` · Boşlukla biten satır

- 0.179.0 · `--example` · Ardışık aynı satırlar

- 0.180.0 · `--example` · İkiden fazla metin satırı

- 0.181.0 · `--example` · Diyalog içinde zaman oku

- 0.182.0 · `--example` · Görünür olabilecek HTML biçim etiketi

- 0.183.0 · `--example` · ASS biçimlendirme bloğu

- 0.184.0 · `--example` · Kodlanmış HTML özel karakteri

- 0.185.0 · `--example` · Harf veya rakam içermeyen parça

- 0.186.0 · `--example` · Eşleşmeyen parantez sayıları

- 0.187.0 · `--example` · Diyalog içinde milisaniyeli zaman kodu

- 0.188.0 · `--example` · Yazı olarak kalan ters eğik çizgi ve n

- 0.189.0 · `--example` · Virgül veya cümle sonu işaretinden önce boşluk

- 0.190.0 · `--example` · En az üç soru veya ünlem işareti

- 0.191.0 · `--example` · İçi boş ayraçlar

- 0.192.0 · `--example` · Çok satırlı metinde tek başına duran sayı

- 0.193.0 · `--example` · Diyalog içinde WEBVTT başlığı

- 0.194.0 · `--example` · Metinde kalan HTML satır sonu

- 0.195.0 · `--example` · Tek sayıda düz çift tırnak

- 0.196.0 · `--example` · Tek satırda yalnızca konuşmacı etiketi

- 0.197.0 · `--example` · Tek başına konuşma çizgisi

- 0.198.0 · `--example` · Arka arkaya yinelenen sözcük

- 0.199.0 · `--catalog` · Tüm kuralların adını ve önerisini JSON olarak listeler.

- 0.200.0 · `--self-test` · Yerleşik örneklerin tamamını sınar ve başarısız kuralları bildirir.

## Additional statistics

Count is zero for empty samples. Population standard deviation and unscaled median absolute deviation return null for empty samples.

- `--metric count_characters` · Çıktı parçası başına karakter

- `--metric count_words` · Parça başına boşlukla ayrılmış sözcük

- `--metric count_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--metric count_keep_ms` · Birleşik koruma aralığı süresi (ms)

- `--metric count_cut_ms` · İki koruma arası çıkarılan süre (ms)

- `--metric count_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--metric count_fragments` · Kaynak altyazı başına çıktı sayısı

- `--metric count_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms)

- `--metric count_visible_ms` · Kaynak altyazı başına korunan süre (ms)

- `--metric count_line_chars` · Çıktıdaki her satırın karakter sayısı

- `--metric stdev_characters` · Çıktı parçası başına karakter

- `--metric stdev_words` · Parça başına boşlukla ayrılmış sözcük

- `--metric stdev_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--metric stdev_keep_ms` · Birleşik koruma aralığı süresi (ms)

- `--metric stdev_cut_ms` · İki koruma arası çıkarılan süre (ms)

- `--metric stdev_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--metric stdev_fragments` · Kaynak altyazı başına çıktı sayısı

- `--metric stdev_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms)

- `--metric stdev_visible_ms` · Kaynak altyazı başına korunan süre (ms)

- `--metric stdev_line_chars` · Çıktıdaki her satırın karakter sayısı

- `--metric mad_characters` · Çıktı parçası başına karakter

- `--metric mad_words` · Parça başına boşlukla ayrılmış sözcük

- `--metric mad_gap_ms` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--metric mad_keep_ms` · Birleşik koruma aralığı süresi (ms)

- `--metric mad_cut_ms` · İki koruma arası çıkarılan süre (ms)

- `--metric mad_lost_ms` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--metric mad_fragments` · Kaynak altyazı başına çıktı sayısı

- `--metric mad_start_gap_ms` · Ardışık çıktı başlangıçları arası süre (ms)

- `--metric mad_visible_ms` · Kaynak altyazı başına korunan süre (ms)

- `--metric mad_line_chars` · Çıktıdaki her satırın karakter sayısı

## Metric limits

Use repeatable inclusive limits with a finite nonnegative decimal. Values are measured automatically. Missing samples fail with unavailable. The limits array contains each verdict. Exit 1 on failed checks and 2 on invalid input. Existing checks remain active.

- `--ceiling mean_characters=N` · Çıktı parçası başına karakter

- `--ceiling mean_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--ceiling mean_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--ceiling mean_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--ceiling mean_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--ceiling mean_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--ceiling mean_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--ceiling mean_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--ceiling mean_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--ceiling mean_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--ceiling median_characters=N` · Çıktı parçası başına karakter

- `--ceiling median_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--ceiling median_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--ceiling median_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--ceiling median_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--ceiling median_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--ceiling median_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--ceiling median_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--ceiling median_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--ceiling median_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--ceiling p90_characters=N` · Çıktı parçası başına karakter

- `--ceiling p90_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--ceiling p90_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--ceiling p90_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--ceiling p90_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--ceiling p90_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--ceiling p90_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--ceiling p90_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--ceiling p90_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--ceiling p90_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--ceiling range_characters=N` · Çıktı parçası başına karakter

- `--ceiling range_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--ceiling range_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--ceiling range_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--ceiling range_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--ceiling range_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--ceiling range_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--ceiling range_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--ceiling range_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--ceiling range_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--floor mean_characters=N` · Çıktı parçası başına karakter

- `--floor mean_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--floor mean_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--floor mean_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--floor mean_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--floor mean_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--floor mean_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--floor mean_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--floor mean_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--floor mean_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--floor median_characters=N` · Çıktı parçası başına karakter

- `--floor median_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--floor median_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--floor median_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--floor median_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--floor median_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--floor median_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--floor median_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--floor median_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--floor median_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--floor p90_characters=N` · Çıktı parçası başına karakter

- `--floor p90_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--floor p90_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--floor p90_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--floor p90_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--floor p90_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--floor p90_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--floor p90_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--floor p90_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--floor p90_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--floor range_characters=N` · Çıktı parçası başına karakter

- `--floor range_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--floor range_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--floor range_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--floor range_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--floor range_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--floor range_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--floor range_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--floor range_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--floor range_line_chars=N` · Çıktıdaki her satırın karakter sayısı

Save a previous run with --metric NAME --envelope --report FILE. Supply --baseline FILE --drift NAME=N on the new run. Match inputs and settings yourself. Tool and schema are verified, but settings are not recorded. Both increases and decreases count.

- `--drift mean_characters=N` · Çıktı parçası başına karakter

- `--drift mean_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--drift mean_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--drift mean_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--drift mean_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--drift mean_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--drift mean_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--drift mean_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--drift mean_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--drift mean_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--drift median_characters=N` · Çıktı parçası başına karakter

- `--drift median_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--drift median_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--drift median_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--drift median_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--drift median_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--drift median_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--drift median_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--drift median_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--drift median_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--drift p90_characters=N` · Çıktı parçası başına karakter

- `--drift p90_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--drift p90_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--drift p90_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--drift p90_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--drift p90_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--drift p90_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--drift p90_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--drift p90_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--drift p90_line_chars=N` · Çıktıdaki her satırın karakter sayısı

- `--drift range_characters=N` · Çıktı parçası başına karakter

- `--drift range_words=N` · Parça başına boşlukla ayrılmış sözcük

- `--drift range_gap_ms=N` · Baş ve son dahil pozitif boşluk süresi (ms)

- `--drift range_keep_ms=N` · Birleşik koruma aralığı süresi (ms)

- `--drift range_cut_ms=N` · İki koruma arası çıkarılan süre (ms)

- `--drift range_lost_ms=N` · Kaynak altyazı başına kayıp (ms), sıfırlar dahil

- `--drift range_fragments=N` · Kaynak altyazı başına çıktı sayısı

- `--drift range_start_gap_ms=N` · Ardışık çıktı başlangıçları arası süre (ms)

- `--drift range_visible_ms=N` · Kaynak altyazı başına korunan süre (ms)

- `--drift range_line_chars=N` · Çıktıdaki her satırın karakter sayısı

## --profile FILE

UTF-8 JSON with schema 1, tool "cueseam" and metrics mapping names to {} or supported numeric bounds. CLI metrics merge. Duplicate bounds are errors. Drift requires --baseline.

- Profile metrics count_characters

- Profile metrics count_cut_ms

- Profile metrics count_fragments

- Profile metrics count_gap_ms

- Profile metrics count_keep_ms

- Profile metrics count_line_chars

- Profile metrics count_lost_ms

- Profile metrics count_start_gap_ms

- Profile metrics count_visible_ms

- Profile metrics count_words

- Profile metrics mad_characters

- Profile metrics mad_cut_ms

- Profile metrics mad_fragments

- Profile metrics mad_gap_ms

- Profile metrics mad_keep_ms

- Profile metrics mad_line_chars

- Profile metrics mad_lost_ms

- Profile metrics mad_start_gap_ms

- Profile metrics mad_visible_ms

- Profile metrics mad_words

- Profile metrics mean_characters

- Profile metrics mean_cut_ms

- Profile metrics mean_fragments

- Profile metrics mean_gap_ms

- Profile metrics mean_keep_ms

- Profile metrics mean_line_chars

- Profile metrics mean_lost_ms

- Profile metrics mean_start_gap_ms

- Profile metrics mean_visible_ms

- Profile metrics mean_words

- Profile metrics median_characters

- Profile metrics median_cut_ms

- Profile metrics median_fragments

- Profile metrics median_gap_ms

- Profile metrics median_keep_ms

- Profile metrics median_line_chars

- Profile metrics median_lost_ms

- Profile metrics median_start_gap_ms

- Profile metrics median_visible_ms

- Profile metrics median_words

- Profile metrics p90_characters

- Profile metrics p90_cut_ms

- Profile metrics p90_fragments

- Profile metrics p90_gap_ms

- Profile metrics p90_keep_ms

- Profile metrics p90_line_chars

- Profile metrics p90_lost_ms

- Profile metrics p90_start_gap_ms

- Profile metrics p90_visible_ms

- Profile metrics p90_words

- Profile metrics range_characters

- Profile metrics range_cut_ms

- Profile metrics range_fragments

- Profile metrics range_gap_ms

- Profile metrics range_keep_ms

- Profile metrics range_line_chars

- Profile metrics range_lost_ms

- Profile metrics range_start_gap_ms

- Profile metrics range_visible_ms

- Profile metrics range_words

- Profile metrics stdev_characters

- Profile metrics stdev_cut_ms

- Profile metrics stdev_fragments

- Profile metrics stdev_gap_ms

- Profile metrics stdev_keep_ms

- Profile metrics stdev_line_chars

- Profile metrics stdev_lost_ms

- Profile metrics stdev_start_gap_ms

- Profile metrics stdev_visible_ms

- Profile metrics stdev_words

### Profile audit

Map rule names under "audit" to nonnegative integer allowances. A count above the allowance fails. Do not repeat these rules via --audit. See audit.verdicts.

- Profile rules repeat-word

- Profile rules dash-only

- Profile rules speaker-only

- Profile rules quote-pair

- Profile rules markup-break

- Profile rules vtt-header

- Profile rules index-line

- Profile rules empty-brackets

- Profile rules repeat-punctuation

- Profile rules space-before-stop

- Profile rules literal-break

- Profile rules timestamp-text

- Profile rules unbalanced

- Profile rules punctuation-only

- Profile rules entity

- Profile rules ass-tag

- Profile rules html-tag

- Profile rules arrow

- Profile rules three-lines

- Profile rules duplicate-line

- Profile rules line-tail

- Profile rules line-indent

- Profile rules controls

- Profile rules soft-hyphen

- Profile rules bidi

- Profile rules non-nfc

- Profile rules embedded-bom

- Profile rules replacement

- Profile rules zero-width

- Profile rules nbsp

- Profile rules tab

- Profile rules double-space

### Profile warnings

List audit keys under "warn" to record overages without failing the run. Independent failures still apply.

- Profile warn repeat-word

- Profile warn dash-only

- Profile warn speaker-only

- Profile warn quote-pair

- Profile warn markup-break

- Profile warn vtt-header

- Profile warn index-line

- Profile warn empty-brackets

- Profile warn repeat-punctuation

- Profile warn space-before-stop

- Profile warn literal-break

- Profile warn timestamp-text

- Profile warn unbalanced

- Profile warn punctuation-only

- Profile warn entity

- Profile warn ass-tag

- Profile warn html-tag

- Profile warn arrow

- Profile warn three-lines

- Profile warn duplicate-line

- Profile warn line-tail

- Profile warn line-indent

- Profile warn controls

- Profile warn soft-hyphen

- Profile warn bidi

- Profile warn non-nfc

- Profile warn embedded-bom

- Profile warn replacement

- Profile warn zero-width

- Profile warn nbsp

- Profile warn tab

- Profile warn double-space

### Profile flags

Use a list of switch names without leading dashes under "flags". Switches add to CLI options. No input, output, baseline paths or raw key disclosure settings are accepted.

- Profile flags compact

- Profile flags summary

- Profile flags envelope

- Profile flags positions

- Profile flags explain

- Profile flags coverage

- Profile flags seams

- Profile flags source-map

- Profile flags durations

- Profile flags concurrency

- Profile flags check

- Profile flags check-plan-loss

### --profile-help

Print a machine-readable capability catalog and exit. This catalog describes the accepted fields. It is not itself an input profile.

- Profile  catalog metrics

- Profile  catalog bounds

- Profile  catalog audit

- Profile  catalog flags

Use --near-ms 2500 with --insert-ms to select the nearest legal title start. Ties choose the earlier time. A null start means no slot fits.

Use --direction before or --direction after with --near-ms to restrict starts to one side of the requested time. The exact requested time is allowed on both sides.

Set --max-insert-shift-ms with --near-ms to reject distant starts. A rejected suggestion includes rejected_start_ms and reason shift_limit.

Add --insert-fps 30000/1001 or an integer to --near-ms for a zero-based frame index. Eligibility uses exact frame time before millisecond rounding.

Nearest title suggestions include source_spans mapping the millisecond title interval to its retained source segments. End times are exclusive.

Use --max-crossings N with --insert-ms to bound cuts strictly inside a title. Padding applies to cue gaps. Use --stay-in-shot separately for padded shot boundaries.

With --stay-in-shot, --cut-buffer-ms controls clearance around internal cuts independently of --insert-pad-ms at cue and timeline boundaries.

A failed nearest suggestion reports no_space, direction, frame_grid or shift_limit in reason.

Use --top-windows N with --near-ms for up to 50 suggestions, one per legal interval. Ranking uses exact frame distances and earlier ties.

Ranked windows include movement.earlier and movement.later in milliseconds or whole frames, constrained by direction and shift limit.

Use --near-source-ms instead of --near-ms to project a retained source point to the output timeline. Removed points are rejected.

With --near-source-ms use --snap-source before, after or nearest to relocate a removed anchor. source_adjustment_ms is separate from output shift constraints.

Use --snap-limit-ms with --snap-source to reject excessive source relocation before placing a title. The output shift limit remains independent.

Source requests include source_displacement with the final source start, signed shift and cut_delta_ms attributable to removed footage.

Each ranked window carries source_spans and, for source requests, its own displacement and anchor metadata.

Use --source-window START END with --insert-ms to keep the entire millisecond title inside a half-open source range, even across edits.

Source windows report window_retained_ms. Failure reasons distinguish source_removed, source_short and source_conflict from a globally empty timeline.

Use --longest-insert alongside --insert-ms for the longest feasible duration and earliest start under gap, padding, crossing and source constraints. This precedes frame alignment and near-time filters.

Use --require-insert for exit 1 if insertion constraints or the requested nearest selection cannot be satisfied.

Repeat --reserve-ms START END to exclude half-open output ranges from insertion suggestions and longest-duration searches. Touching a boundary is allowed.

reservation_impact lists excluded legal starts as inclusive ranges and counts overlapping reservations once.

Use --start-slack-ms N to require N milliseconds of legal movement on either side before applying frame or near-time preferences.

Use --pack-gap-ms N with --insert-ms to maximize equal-length titles separated by at least N ms. Runs encode first start and count using stride_ms. This is a millisecond plan before frame and near-time preferences.

Combine --pack-gap-ms with --insert-fps to align every title to a frame. Runs use start_frame and stride_frames. Exact rational times enforce separation.

Use --require-titles N with --pack-gap-ms to fail with exit 1 if packing falls short. The plan includes required and shortfall. --require-insert may separately require a nearby suggestion.

Use --pack-page OFFSET LIMIT with --pack-gap-ms for up to 1000 individual starts. Offsets are zero-based, title numbers are one-based. Frame plans preserve frame indices.

Add --pack-ends to --pack-page for exclusive ends. Frame durations round up independently of the gap. Check available space for the rounded tail.

Use --whole-frames with --insert-fps and --pack-gap-ms to reserve the rounded-up duration and gap separately and trim legal starts for the rounded tail.

Whole-frame plans report capacity losses from start alignment separately from rounded duration and gap.

Failed --require-titles plans include suggested_gap_ms, the largest feasible integer gap within the request, or null when impossible. The gate still fails and the plan does not change.

With --longest-insert and a missed --require-titles quota, suggested_duration_ms is the longest feasible duration up to the requested value at the original gap. Null means infeasible.

When --pack-page is active, failed quota checks show paged alternatives for each feasible suggestion separately, using the original offset and limit.

A missed title quota reports first_constraint, testing available space, separation, frame alignment and rounded frame fit in that order.

Packing with --max-cps reports max_title_chars and, when a shorter duration is suggested, shortened_max_chars. Budgets round down using nominal milliseconds.

--title-text with --max-cps and --pack-gap-ms previews minimum reading duration and additional milliseconds needed. It ignores CR/LF, omits title text from the result and does not set exit status.

When --longest-insert suggests shortening a title, --title-text and --max-cps report shortened_title_fit, including the extra reading time needed.

For --require-titles and --title-text, an unreadable or undersized plan offers readable_alternative at the minimum readable duration and largest feasible gap up to the request. Null means infeasible.

--require-readable requires a nonblank --title-text, sufficient nominal reading time at --max-cps, and a packed start. Other selected conditions remain active.

Title layout reports one-based wide_lines and maximum code-point width. --require-readable enforces --max-lines and --max-columns on the title alongside existing subtitle checks.

A single overlong title line gets a suggested_break when two lines are allowed. Offset is the zero-based space to replace. Unbreakable titles yield null.

break_preview measures the suggested line break at the original duration and reading speed without changing the gate or including the text.

reading_by_line shows cumulative milliseconds per title line, with empty lines costing zero. Only cumulative totals round up.

reading_cutoff points to the first unreadable character at the requested speed, with one-based line and column numbers. Null means the text fits.

word_budget counts complete and remaining whitespace-separated words at the requested reading speed. Line endings do not consume the character budget.

--title-wpm N adds a whitespace-word speed ceiling alongside --max-cps. The readable gate and duration suggestion honor both. Word counts depend on whitespace and may not fit all languages.

shortened_word_budget applies the same --title-wpm ceiling to the proposed shorter duration, leaving the requested plan unchanged.

Readable alternatives honor a validated line-break preview and both reading-time limits, returning its break offset when needed.

Readable alternatives include both suggested line lengths and safely handle an unavailable break preview.

Title reading duration consistently excludes all line separators recognized by the existing layout and word analysis.

Balanced title breaks can replace a run of ordinary spaces, report the exact replacement span, and correctly preview reading time.

Titles that cannot fit two lines can suggest an exact multi-line whole-word wrap and use that preview for reading capacity.

Wrap overwide lines in existing multiline titles while preserving original line breaks, offsets and the overall line-count limit.

Report the smallest title column limit reachable by wrapping without removing existing line breaks, or null if the line limit is impossible.

[MIT license](LICENSE)
