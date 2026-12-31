"""Map subtitle cues to a timeline of retained source intervals."""
import argparse
import unicodedata
from collections import Counter
import json
import re
import sys
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
from contextlib import ExitStack

__version__ = "0.651.0"


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str


def timestamp(value):
    match = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})", value)
    if not match:
        raise ValueError(f"Invalid timestamp {value!r}")
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def parse(data):
    data = data.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not data:
        raise ValueError("Empty SRT")
    cues = []
    for i, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", data), 1):
        lines = block.splitlines()
        if lines[0].strip().isdigit():
            lines.pop(0)
        # An arrow in dialogue is not a second timing line. Reject a
        # timestamp followed by an arrow to catch missing block separators.
        if len(lines) < 2 or any(re.match(r"\s*\d+:\d+:\d+(?:[.,]\d+)?\s*-->", x)
                                for x in lines[1:]):
            raise ValueError(f"Malformed cue {i}")
        start, end = map(timestamp, map(str.strip, lines[0].split("-->")))
        if end <= start:
            raise ValueError(f"Invalid duration for cue {i}")
        cues.append(Cue(start, end, "\n".join(lines[1:])))
    return cues


def intervals(ranges):
    result = []
    for start, end in ranges:
        if type(start) is not int or type(end) is not int or not 0 <= start < end:
            raise ValueError("Expected nonnegative increasing milliseconds")
        if result and start < result[-1][1]:
            raise ValueError("Keep intervals must be ordered and disjoint")
        if result and start == result[-1][1]:
            result[-1] = (result[-1][0], end)
        else:
            result.append((start, end))
    if not result:
        raise ValueError("No intervals")
    return result


def project(cues, ranges):
    ranges = intervals(ranges)
    ends, offsets = [], []
    offset = 0
    for start, end in ranges:
        ends.append(end)
        offsets.append(offset - start)
        offset += end - start

    parts = []
    for i, cue in enumerate(cues, 1):
        # Skip all ranges that end at or before this cue starts.
        j = bisect_right(ends, cue.start)
        while j < len(ranges) and ranges[j][0] < cue.end:
            a = max(ranges[j][0], cue.start) + offsets[j]
            b = min(ends[j], cue.end) + offsets[j]
            if a < b:
                parts.append((i, Cue(a, b, cue.text)))
            j += 1
    return sorted(parts, key=lambda item: item[1].start)


def format_time(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"


def render(parts):
    return "\n\n".join(
        f"{i}\n{format_time(c.start)} --> {format_time(c.end)}\n{c.text}"
        for i, (_, c) in enumerate(parts, 1)
    ) + ("\n" if parts else "")


def render_vtt(parts):
    from html import escape

    blocks = []
    for _, cue in parts:
        start = format_time(cue.start).replace(",", ".")
        end = format_time(cue.end).replace(",", ".")
        text = escape(cue.text.replace("\0", "\ufffd"), quote=False)
        blocks.append(f"{start} --> {end}\n{text}\n")
    return "WEBVTT\n\n" + "\n".join(blocks)


def gaps(cues):
    # Only interiors are unsafe. An exact meeting of two cues is a legal cut.
    bands = []
    for c in sorted(cues, key=lambda c: c.start):
        if bands and c.start < bands[-1][1]:
            bands[-1][1] = max(bands[-1][1], c.end)
        else:
            bands.append([c.start, c.end])
    return bands


def joint_plan(cues, ranges, max_shift=None, *, min_keep=1, min_gap=1, source_duration=None):
    """Keep all spans and internal gaps positive. Never auto-edit the source."""
    if max_shift is not None and (type(max_shift) is not int or max_shift < 0):
        raise ValueError("Maximum shift must be a nonnegative integer")
    for name, length in (("min_keep", min_keep), ("min_gap", min_gap)):
        if type(length) is not int or length < 1:
            raise ValueError(f"{name} must be a positive integer in ms")
    ranges = intervals(ranges)
    if source_duration is not None:
        if type(source_duration) is not int or source_duration < 1:
            raise ValueError("Source duration must be a positive integer")
        if ranges[-1][1] > source_duration:
            raise ValueError("Keep interval exceeds source duration")
    bands = gaps(cues)
    band = 0
    points = [t for span in ranges for t in span]
    affected = []
    back = []
    # For each endpoint retain the best path ending at each candidate.
    # Cost is lexicographic (unresolved edges, total absolute motion).
    costs = {-1: (0, 0)}
    for index, t in enumerate(points):
        # Endpoints are sorted. A band ending here can be retired forever.
        while band < len(bands) and bands[band][1] <= t:
            band += 1
        unsafe = band < len(bands) and bands[band][0] < t
        if not unsafe and len(costs) == 1:
            # Staying put is always feasible. With one predecessor it must
            # be the original previous point, so no choice needs recording.
            costs = {t: next(iter(costs.values()))}
            back.append(None)
            continue
        candidates = [t]
        if unsafe:
            affected.append(index)
            candidates.extend(x for x in bands[band]
                              if (max_shift is None or abs(x - t) <= max_shift)
                              and (source_duration is None or x <= source_duration))
        # Odd endpoints close a keep, even ones close a gap. Never
        # shorten pre-existing undersized spans. The first edge is free.
        floor = min_keep if index % 2 else min_gap
        distance = min(floor, t - points[index-1]) if index else 1
        previous = {}
        next_costs = {}
        for x in candidates:
            best = None
            for y, score in costs.items():
                if x - y >= distance and (best is None or (score, y) < best):
                    best = (score, y)
            if best is not None:
                (misses, movement), y = best
                previous[x] = y
                next_costs[x] = (misses + int(unsafe and x == t), movement + abs(x-t))
        costs = next_costs
        back.append(previous)

    # Staying in place is always feasible. Ties prefer earlier times
    # comparing from the last boundary backwards.
    (unresolved, shift), last = min((cost, x) for x, cost in costs.items())
    chosen = points.copy()
    for i in range(len(back) - 1, -1, -1):
        chosen[i] = last
        if i:
            last = points[i-1] if back[i] is None else back[i][last]
    edges = [dict(segment=i//2 + 1, edge="out" if i % 2 else "in",
                  source_ms=points[i],
                  suggested_ms=chosen[i] if chosen[i] != points[i] else None)
             for i in affected]
    planned = [chosen[i:i+2] for i in range(0, len(chosen), 2)]
    return edges, dict(keep_ms=planned, unresolved=unresolved, total_shift_ms=shift,
                       duration_delta_ms=sum(b-a for a, b in planned)
                       - sum(b-a for a, b in ranges))


def audit(cues, ranges, minimum=500, max_shift=None, *, min_keep=1, min_gap=1, source_duration=None):
    # Projection, event accounting and planning all need the same cues.
    if not isinstance(cues, (list, tuple)):
        cues = tuple(cues)
    ranges = intervals(ranges)
    parts = project(cues, ranges)
    by_id = [[] for _ in cues]
    for idx, part in parts:
        by_id[idx-1].append([part.start, part.end])
    events = []
    for i, (c, spans) in enumerate(zip(cues, by_id), 1):
        lost = c.end - c.start - sum(b-a for a, b in spans)
        reasons = []
        if not spans:
            reasons.append("removed")
        elif lost:
            reasons.append("clipped")
        if len(spans) > 1:
            reasons.append("split")
        if any(b-a < minimum for a, b in spans):
            reasons.append("short")
        if reasons:
            events.append(dict(cue=i, flags=reasons, lost_ms=lost, output_ms=spans))

    edges, plan = joint_plan(cues, ranges, max_shift, min_keep=min_keep, min_gap=min_gap,
                             source_duration=source_duration)
    return dict(source_cues=len(cues), output_cues=len(parts),
                duration_ms=sum(b-a for a, b in ranges), events=events,
                edges=edges, plan=plan), parts


def _write_outputs(report, destination, extra=None, *, compact=False):
    """Reserve every new name before writing. Remove our files on failure."""
    with ExitStack() as rollback:
        with ExitStack() as streams:
            def create(path):
                stream = streams.enter_context(path.open("x", encoding="utf-8", newline="\n"))
                rollback.callback(path.unlink, missing_ok=True)
                return stream

            output = sys.stdout if destination == "-" else create(Path(destination))
            if extra is not None:
                path, text = extra
                create(path).write(text)
            json.dump(report, output, indent=None if compact else 2, ensure_ascii=True,
                      separators=(",", ":") if compact else None)
            output.write("\n")
            output.flush()
        rollback.pop_all()


def plan_impact(cues, parts, planned):
    def durations(fragments):
        totals = [0] * len(cues)
        for i, part in fragments:
            totals[i - 1] += part.end - part.start
        return totals

    before = durations(parts)
    after = durations(project(cues, planned))
    return [dict(cue=i, before_ms=a, after_ms=b)
            for i, (a, b) in enumerate(zip(before, after), 1) if a != b]


def fast_fragments(cues, parts, limit):
    counts = [len(c.text.replace("\n", "").replace("\r", "")) for c in cues]
    results = []
    for output, (i, part) in enumerate(parts, 1):
        duration = part.end - part.start
        count = counts[i - 1]
        if count * 1000 > limit * duration:
            source = cues[i - 1]
            results.append(dict(cue=i, output=output, characters=count, duration_ms=duration,
                                source_passed=count * 1000 <= limit * (source.end - source.start)))
    return results


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("Expected a nonnegative limit")
    return number


def output_gaps(parts, duration):
    end = 0
    for _, part in parts:
        if part.start > end:
            yield end, part.start
        end = max(end, part.end)
    if end < duration:
        yield end, duration


def coverage(parts, duration):
    count = blank = longest = 0
    for start, end in output_gaps(parts, duration):
        blank += end - start
        count += 1
        longest = max(longest, end - start)
    return dict(covered_ms=duration - blank, blank_ms=blank,
                gap_count=count, longest_gap_ms=longest)


def top_gaps(parts, duration, count):
    from heapq import nsmallest
    spans = nsmallest(count, output_gaps(parts, duration), key=lambda p: (p[0]-p[1], p[0]))
    return [dict(start_ms=a, end_ms=b, duration_ms=b-a) for a, b in spans]


def seams(parts, keep):
    ranges = intervals(keep)
    joins = {}
    offset = 0
    for (begin, end), (start, _) in zip(ranges, ranges[1:]):
        offset += end - begin
        joins[offset] = dict(output_ms=offset, cut_ms=[end, start], left=[], right=[])
    for i, part in parts:
        if part.end in joins:
            joins[part.end]["left"].append(i)
        if part.start in joins:
            joins[part.start]["right"].append(i)
    for row in joins.values():
        row["continuing"] = sorted(set(row["left"]).intersection(row["right"]))
    return list(joins.values())


def source_map(parts, keep):
    """Walk time-sorted fragments and retained spans together."""
    ranges = intervals(keep)
    index = offset = 0
    rows = []
    for output, (cue, part) in enumerate(parts, 1):
        start, end = ranges[index]
        while part.start >= offset + (end - start):
            offset += end - start
            index += 1
            start, end = ranges[index]
        shift = start - offset
        rows.append(dict(output=output, cue=cue, segment=index + 1,
                         output_ms=[part.start, part.end],
                         source_ms=[part.start + shift, part.end + shift]))
    return rows


def durations(parts):
    from statistics import median
    values = [p.end - p.start for _, p in parts]
    return dict(min_ms=min(values, default=None), median_ms=median(values) if values else None,
                max_ms=max(values, default=None))


def top_cps(cues, parts, count):
    from fractions import Fraction
    from heapq import nsmallest
    lengths = [len(c.text.replace("\n", "").replace("\r", "")) for c in cues]
    rates = ((-Fraction(lengths[i - 1] * 1000, p.end - p.start), n, i)
             for n, (i, p) in enumerate(parts, 1))
    return [dict(output=n, cue=i, cps=round(float(-rate), 3))
            for rate, n, i in nsmallest(count, rates)]


def concurrency(parts):
    events = Counter()
    for _, p in parts:
        events[p.start] += 1
        events[p.end] -= 1
    previous = active = peak = overlap = 0
    for t, change in sorted(events.items()):
        if active > 1:
            overlap += t - previous
        active += change
        peak = max(peak, active)
        previous = t
    return dict(peak=peak, overlap_ms=overlap)


def summarize(review, status):
    flags = Counter(flag for event in review["events"] for flag in event["flags"])
    return dict(exit_code=status, source_cues=review["source_cues"],
                output_cues=review["output_cues"], duration_ms=review["duration_ms"],
                flags=dict(flags), violations=sorted(review.get("violations", {})),
                fast_count=len(review.get("fast_fragments", [])),
                plan_losses=sum(c["after_ms"] < c["before_ms"]
                                for c in review.get("plan_impact", [])))


METRICS = {
    "mad_line_chars": ("line_chars", "mad"),
    "mad_visible_ms": ("visible_ms", "mad"),
    "mad_start_gap_ms": ("start_gap_ms", "mad"),
    "mad_fragments": ("fragments", "mad"),
    "mad_lost_ms": ("lost_ms", "mad"),
    "mad_cut_ms": ("cut_ms", "mad"),
    "mad_keep_ms": ("keep_ms", "mad"),
    "mad_gap_ms": ("gap_ms", "mad"),
    "mad_words": ("words", "mad"),
    "mad_characters": ("characters", "mad"),
    "stdev_line_chars": ("line_chars", "stdev"),
    "stdev_visible_ms": ("visible_ms", "stdev"),
    "stdev_start_gap_ms": ("start_gap_ms", "stdev"),
    "stdev_fragments": ("fragments", "stdev"),
    "stdev_lost_ms": ("lost_ms", "stdev"),
    "stdev_cut_ms": ("cut_ms", "stdev"),
    "stdev_keep_ms": ("keep_ms", "stdev"),
    "stdev_gap_ms": ("gap_ms", "stdev"),
    "stdev_words": ("words", "stdev"),
    "stdev_characters": ("characters", "stdev"),
    "count_line_chars": ("line_chars", "count"),
    "count_visible_ms": ("visible_ms", "count"),
    "count_start_gap_ms": ("start_gap_ms", "count"),
    "count_fragments": ("fragments", "count"),
    "count_lost_ms": ("lost_ms", "count"),
    "count_cut_ms": ("cut_ms", "count"),
    "count_keep_ms": ("keep_ms", "count"),
    "count_gap_ms": ("gap_ms", "count"),
    "count_words": ("words", "count"),
    "count_characters": ("characters", "count"),
    "mean_characters": ("characters", "mean"),
    "mean_words": ("words", "mean"),
    "mean_gap_ms": ("gap_ms", "mean"),
    "mean_keep_ms": ("keep_ms", "mean"),
    "mean_cut_ms": ("cut_ms", "mean"),
    "mean_lost_ms": ("lost_ms", "mean"),
    "mean_fragments": ("fragments", "mean"),
    "mean_start_gap_ms": ("start_gap_ms", "mean"),
    "mean_visible_ms": ("visible_ms", "mean"),
    "mean_line_chars": ("line_chars", "mean"),
    "median_characters": ("characters", "median"),
    "median_words": ("words", "median"),
    "median_gap_ms": ("gap_ms", "median"),
    "median_keep_ms": ("keep_ms", "median"),
    "median_cut_ms": ("cut_ms", "median"),
    "median_lost_ms": ("lost_ms", "median"),
    "median_fragments": ("fragments", "median"),
    "median_start_gap_ms": ("start_gap_ms", "median"),
    "median_visible_ms": ("visible_ms", "median"),
    "median_line_chars": ("line_chars", "median"),
    "p90_characters": ("characters", "p90"),
    "p90_words": ("words", "p90"),
    "p90_gap_ms": ("gap_ms", "p90"),
    "p90_keep_ms": ("keep_ms", "p90"),
    "p90_cut_ms": ("cut_ms", "p90"),
    "p90_lost_ms": ("lost_ms", "p90"),
    "p90_fragments": ("fragments", "p90"),
    "p90_start_gap_ms": ("start_gap_ms", "p90"),
    "p90_visible_ms": ("visible_ms", "p90"),
    "p90_line_chars": ("line_chars", "p90"),
    "range_characters": ("characters", "range"),
    "range_words": ("words", "range"),
    "range_gap_ms": ("gap_ms", "range"),
    "range_keep_ms": ("keep_ms", "range"),
    "range_cut_ms": ("cut_ms", "range"),
    "range_lost_ms": ("lost_ms", "range"),
    "range_fragments": ("fragments", "range"),
    "range_start_gap_ms": ("start_gap_ms", "range"),
    "range_visible_ms": ("visible_ms", "range"),
    "range_line_chars": ("line_chars", "range"),
}


def measure(requested, cues, parts, keep, review):
    result = {}
    for field in dict.fromkeys(METRICS[m][0] for m in requested):
        values = sorted(metric_values(field, cues, parts, keep, review))
        for metric in requested:
            source, op = METRICS[metric]
            if source != field:
                continue
            if op == "count":
                result[metric] = len(values)
            elif not values:
                result[metric] = None
            else:
                result[metric] = aggregate(values, op)
    return result


def aggregate(values, op):
    if op == "mean":
        return sum(values) / len(values)
    if op == "median":
        from statistics import median
        return median(values)
    if op == "p90":
        return values[(9 * len(values) - 1) // 10]
    if op == "range":
        return values[-1] - values[0]
    if op == "stdev":
        from statistics import pstdev
        return pstdev(values)
    if op == "mad":
        from statistics import median
        center = median(values)
        return median(abs(x - center) for x in values)
    raise ValueError(op)


def metric_values(field, cues, parts, keep, review):
    if field == "characters":
        return (len(p.text.replace("\n", "")) for _, p in parts)
    if field == "words":
        return (len(p.text.split()) for _, p in parts)
    if field == "gap_ms":
        return (b - a for a, b in output_gaps(parts, review["duration_ms"]))
    if field == "keep_ms":
        ranges = intervals(keep)
        return (b - a for a, b in ranges)
    if field == "cut_ms":
        ranges = intervals(keep)
        return (y[0] - x[1] for x, y in zip(ranges, ranges[1:]))
    if field == "lost_ms":
        losses = {r["cue"]: r["lost_ms"] for r in review["events"]}
        return (losses.get(i, 0) for i in range(1, len(cues) + 1))
    if field == "fragments":
        counts = Counter(i for i, _ in parts)
        return (counts[i] for i in range(1, len(cues) + 1))
    if field == "start_gap_ms":
        return (b[1].start - a[1].start for a, b in zip(parts, parts[1:]))
    if field == "visible_ms":
        losses = {r["cue"]: r["lost_ms"] for r in review["events"]}
        return (c.end - c.start - losses.get(i, 0) for i, c in enumerate(cues, 1))
    if field == "line_chars":
        return (len(line) for _, p in parts for line in p.text.splitlines())
    raise ValueError(field)


AUDITS = {
    "repeat-word": lambda x: re.search(r"(?i)\b([^\W\d_]{2,})[ ]+\1\b", x),
    "dash-only": lambda x: re.search(r"(?m)^[-–—] *$", x),
    "speaker-only": lambda x: re.search(r"^[^:\n]{1,40}:$", x),
    "quote-pair": lambda x: re.search(r"^[^\x22]*(?:\x22[^\x22]*\x22[^\x22]*)*\x22[^\x22]*$", x),
    "markup-break": lambda x: re.search(r"(?i)<br\s*/?>", x),
    "vtt-header": lambda x: re.search(r"(?m)^WEBVTT(?:\s|$)", x),
    "index-line": lambda x: re.search(r"(?m)^(?:[0-9]+\n|(?<=\n)[0-9]+$)", x),
    "empty-brackets": lambda x: re.search(r"\[ *\]|\( *\)|\{ *\}", x),
    "repeat-punctuation": lambda x: re.search(r"[?!]{3,}", x),
    "space-before-stop": lambda x: re.search(r" [.,!?;:]", x),
    "literal-break": lambda x: re.search(r"\\[nN]", x),
    "timestamp-text": lambda x: re.search(r"\b\d{2}:[0-5]\d:[0-5]\d[.,]\d{3}\b", x),
    "unbalanced": lambda x: any(x.count(a) != x.count(b) for a, b in ("()", "[]", "{}")),
    "punctuation-only": lambda x: not any(c.isalnum() for c in x),
    "entity": lambda x: re.search(r"&(amp|lt|gt|nbsp|quot|#\d+);", x),
    "ass-tag": lambda x: re.search(r"\{\\[^}]+\}", x),
    "html-tag": lambda x: re.search(r"</?(?:i|b|u|font|br)\b[^>]*>", x, re.I),
    "arrow": lambda x: "-->" in x,
    "three-lines": lambda x: len(x.splitlines()) > 2,
    "duplicate-line": lambda x: any(a == b for a, b in zip(x.splitlines(), x.splitlines()[1:])),
    "line-tail": lambda x: any(line.endswith(" ") for line in x.splitlines()),
    "line-indent": lambda x: any(line.startswith(" ") for line in x.splitlines()),
    "controls": lambda x: any(ord(c) < 32 and ord(c) not in (9, 10, 13) for c in x),
    "soft-hyphen": lambda x: "\u00ad" in x,
    "bidi": lambda x: any(0x202A <= ord(c) <= 0x202E or 0x2066 <= ord(c) <= 0x2069 for c in x),
    "non-nfc": lambda x: unicodedata.normalize("NFC", x) != x,
    "embedded-bom": lambda x: "\ufeff" in x,
    "replacement": lambda x: "\ufffd" in x,
    "zero-width": lambda x: "\u200b" in x,
    "nbsp": lambda x: "\u00a0" in x,
    "tab": lambda x: "\t" in x,
    "double-space": lambda x: "  " in x,
}


ADVICE = {
    "repeat-word": 'Otomatik döküm tekrarı olabilir. Sözcükleri sesle karşılaştırın.',
    "dash-only": 'Konuşmacı işareti boş kalmış olabilir. Komşu satırı inceleyin.',
    "speaker-only": 'Konuşma metni kopmuş olabilir. Takip eden diyaloğu inceleyin.',
    "quote-pair": 'Alıntı yarım olabilir. Sonraki parçada kapanıp kapanmadığına bakın.',
    "markup-break": 'Satır etiketi desteklenmeyebilir. Satır sonu dönüşümünü kontrol edin.',
    "vtt-header": 'Dosya başlığı görünür olabilir. Birleştirme noktasını inceleyin.',
    "index-line": 'Sıra numarası diyaloğa karışmış olabilir. Blok ayırıcısını inceleyin.',
    "empty-brackets": 'Sahne açıklaması eksik olabilir. Kaynak metne bakın.',
    "repeat-punctuation": 'Vurgu abartılı görünebilir. Ses tonunu doğrulayın.',
    "space-before-stop": 'Noktalama yeni satıra düşebilir. Dilin boşluk kuralını inceleyin.',
    "literal-break": 'Kaçış kodu ekranda kalabilir. Gerçek satır sonuyla önizleyin.',
    "timestamp-text": 'Zaman kodu ekranda görünebilir. Kaynak zaman satırını kontrol edin.',
    "unbalanced": 'Ayraç başka parçada kapanabilir. Ardışık metinleri birlikte okuyun.',
    "punctuation-only": 'Metin eksik olabilir. Ses efektini ve komşu altyazıları inceleyin.',
    "entity": 'Karakter kodu iki kez kaçışlanabilir. Önizlemede simgeyi doğrulayın.',
    "ass-tag": 'ASS komutları SRT içinde görünebilir. Biçim dönüşümünü inceleyin.',
    "html-tag": 'Etiket düz metin olarak görünebilir. Hedef oynatıcıda deneyin.',
    "arrow": 'Ok işareti zaman satırıyla karışabilir. Diyaloğun parçası olduğunu doğrulayın.',
    "three-lines": 'Fazla satır görüntüyü kapatabilir. Okuma süresini koruyarak bölmeyi deneyin.',
    "duplicate-line": 'Aynı satır iki kez gösterilebilir. Konuşmayla karşılaştırın.',
    "line-tail": 'Son boşluk satır ölçüsünü artırabilir. Satır sonunu inceleyin.',
    "line-indent": 'Girinti hizayı kaydırabilir. İlk karakteri oynatıcıda kontrol edin.',
    "controls": 'Denetim kodu görüntülemeyi bozabilir. Kaynak kodlamasını doğrulayın.',
    "soft-hyphen": 'Yumuşak tire yalnız satır sonunda görünebilir. Bölünme yerini inceleyin.',
    "bidi": 'Yazı yönü görünümü değiştirir. Çift yönlü dil kullanımını kontrol edin.',
    "non-nfc": 'Aynı görünen harflerin kodları farklı olabilir. NFC sonuçlarını karşılaştırın.',
    "embedded-bom": 'Birleştirilmiş metinden işaret kalmış olabilir. Dosya sınırlarını inceleyin.',
    "replacement": 'Kod çözme sırasında veri kaybolmuş olabilir. Özgün baytları doğru kodlamayla açın.',
    "zero-width": 'Görünmez boşluk metin karşılaştırmasını etkiler. Kaynakta sözcük sınırına bakın.',
    "nbsp": 'Bölünemez boşluk olağan boşluk gibi görünür. Satır kırma amacını kontrol edin.',
    "tab": 'Sekme genişliği uygulamaya göre değişir. Boşluk beklentisini doğrulayın.',
    "double-space": 'Çift boşluk eşleşmeyi veya hizayı değiştirebilir. Tek boşlukla karşılaştırın.',
}


POSITION_RULES = {
    "repeat-word": None,
    "dash-only": None,
    "speaker-only": None,
    "quote-pair": None,
    "markup-break": None,
    "vtt-header": None,
    "index-line": None,
    "empty-brackets": None,
    "repeat-punctuation": None,
    "space-before-stop": None,
    "literal-break": None,
    "timestamp-text": None,
    "unbalanced": None,
    "punctuation-only": None,
    "entity": None,
    "ass-tag": None,
    "html-tag": None,
    "arrow": '\\-\\->',
    "three-lines": '\\A(?:[^\\n]*\\n){2}[^\\n]*',
    "duplicate-line": '(?m)^(.+)\\n\\1$',
    "line-tail": '(?m) $',
    "line-indent": '(?m)^ ',
    "controls": '[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]',
    "soft-hyphen": '\xad',
    "bidi": '[\\u202a-\\u202e\\u2066-\\u2069]',
    "non-nfc": None,
    "embedded-bom": '\ufeff',
    "replacement": '�',
    "zero-width": '\u200b',
    "nbsp": '\xa0',
    "tab": '\\\t',
    "double-space": '\\ \\ ',
}


def evidence_span(rule, text, match):
    if hasattr(match, "span"):
        return list(match.span())
    pattern = POSITION_RULES[rule]
    if pattern:
        hit = re.search(pattern, text)
        if hit:
            return list(hit.span())
    # A whole-field predicate has no unique offending character.
    return [0, len(text)]


EXAMPLES = {
    "repeat-word": ('Test test', 'Test edildi.'),
    "dash-only": ('–', '– Evet.'),
    "speaker-only": ('Ada:', 'Ada: Evet.'),
    "quote-pair": ('"abc', '"abc"'),
    "markup-break": ('a<br/>b', 'a\nb'),
    "vtt-header": ('WEBVTT', 'Başlık'),
    "index-line": ('abc\n123', 'abc'),
    "empty-brackets": ('a []', '[Ses]'),
    "repeat-punctuation": ('Ne?!?', 'Ne?'),
    "space-before-stop": ('Merhaba !', 'Merhaba!'),
    "literal-break": ('a\\Nb', 'a\nb'),
    "timestamp-text": ('a 00:01:02.300', 'Saat üç.'),
    "unbalanced": ('[music', 'Merhaba dünya.'),
    "punctuation-only": ('...', 'Merhaba dünya.'),
    "entity": ('a &amp; b', 'Merhaba dünya.'),
    "ass-tag": ('{\\i1}a', 'Merhaba dünya.'),
    "html-tag": ('<i>ok</i>', 'Merhaba dünya.'),
    "arrow": ('a --> b', 'Merhaba dünya.'),
    "three-lines": ('a\nb\nc', 'Merhaba dünya.'),
    "duplicate-line": ('abc\nabc', 'Merhaba dünya.'),
    "line-tail": ('a \nb', 'Merhaba dünya.'),
    "line-indent": (' a', 'Merhaba dünya.'),
    "controls": ('a\x01b', 'Merhaba dünya.'),
    "soft-hyphen": ('a\xadb', 'Merhaba dünya.'),
    "bidi": ('a\u202eb', 'Merhaba dünya.'),
    "non-nfc": ('é', 'Merhaba dünya.'),
    "embedded-bom": ('a\ufeffb', 'Merhaba dünya.'),
    "replacement": ('a�b', 'Merhaba dünya.'),
    "zero-width": ('a\u200bb', 'Merhaba dünya.'),
    "nbsp": ('a\xa0b', 'Merhaba dünya.'),
    "tab": ('a\tb', 'Merhaba dünya.'),
    "double-space": ('a  b', 'Merhaba dünya.'),
}


def run_example(rule):
    flagged, clean = EXAMPLES[rule]
    check = AUDITS[rule]
    found = check(flagged)
    return dict(rule=rule, flagged=flagged, clean=clean,
                span=evidence_span(rule, flagged, found) if found else None,
                passed=bool(found) and not bool(check(clean)), advice=ADVICE[rule])


class ProfileHelp(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        info = dict(tool=parser.prog, schema=1)
        info["metrics"] = sorted(PROFILE_METRICS)
        info["bounds"] = {k: sorted(v) for k, v in LIMITS.items()}
        info["audit"] = {k: k in PROFILE_WARN for k in sorted(PROFILE_RULES)}
        info["flags"] = sorted(PROFILE_FLAGS)
        print(json.dumps(info, sort_keys=True, indent=2))
        parser.exit()


class CatalogAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        rows = [dict(rule=key, advice=ADVICE[key], example=key in EXAMPLES,
                     positions=key in POSITION_RULES) for key in sorted(AUDITS)]
        print(json.dumps(rows, indent=2, ensure_ascii=True))
        parser.exit()


class SelfTestAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        failed = [key for key in sorted(AUDITS)
                  if key not in EXAMPLES or not run_example(key)["passed"]]
        print(json.dumps(dict(tool=parser.prog, version=__version__,
                              tested=len(AUDITS), failed=failed)))
        parser.exit(int(bool(failed)))


class ExampleAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        result = run_example(values)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        parser.exit(0 if result["passed"] else 1)


class Audit:
    """Count all matches and bound detailed evidence per rule."""
    def __init__(self, selected, explain=False, positions=False):
        self.positions = positions
        self.explain = explain
        self.rules = dict.fromkeys(AUDITS if "all" in selected else selected)
        self.counts = Counter()
        self.examples = {}

    def check(self, x, **location):
        for rule in self.rules:
            if match := AUDITS[rule](x):
                self.counts[rule] += 1
                if self.counts[rule] <= 10:
                    item = location.copy()
                    if self.positions and rule in POSITION_RULES:
                        item["span"] = evidence_span(rule, x, match)
                    self.examples.setdefault(rule, []).append(item)

    def report(self, summary):
        data = dict(counts={rule: self.counts[rule] for rule in self.rules})
        if not summary:
            data["examples"] = self.examples
        if self.explain:
            data["advice"] = {k: ADVICE[k] for k in self.counts if k in ADVICE}
        return data


LIMITS = {
    "drift": ['count_characters', 'count_cut_ms', 'count_fragments', 'count_gap_ms', 'count_keep_ms', 'count_line_chars', 'count_lost_ms', 'count_start_gap_ms', 'count_visible_ms', 'count_words', 'mad_characters', 'mad_cut_ms', 'mad_fragments', 'mad_gap_ms', 'mad_keep_ms', 'mad_line_chars', 'mad_lost_ms', 'mad_start_gap_ms', 'mad_visible_ms', 'mad_words', 'mean_characters', 'mean_cut_ms', 'mean_fragments', 'mean_gap_ms', 'mean_keep_ms', 'mean_line_chars', 'mean_lost_ms', 'mean_start_gap_ms', 'mean_visible_ms', 'mean_words', 'median_characters', 'median_cut_ms', 'median_fragments', 'median_gap_ms', 'median_keep_ms', 'median_line_chars', 'median_lost_ms', 'median_start_gap_ms', 'median_visible_ms', 'median_words', 'p90_characters', 'p90_cut_ms', 'p90_fragments', 'p90_gap_ms', 'p90_keep_ms', 'p90_line_chars', 'p90_lost_ms', 'p90_start_gap_ms', 'p90_visible_ms', 'p90_words', 'range_characters', 'range_cut_ms', 'range_fragments', 'range_gap_ms', 'range_keep_ms', 'range_line_chars', 'range_lost_ms', 'range_start_gap_ms', 'range_visible_ms', 'range_words', 'stdev_characters', 'stdev_cut_ms', 'stdev_fragments', 'stdev_gap_ms', 'stdev_keep_ms', 'stdev_line_chars', 'stdev_lost_ms', 'stdev_start_gap_ms', 'stdev_visible_ms', 'stdev_words'],
    "floor": ['count_characters', 'count_cut_ms', 'count_fragments', 'count_gap_ms', 'count_keep_ms', 'count_line_chars', 'count_lost_ms', 'count_start_gap_ms', 'count_visible_ms', 'count_words', 'mad_characters', 'mad_cut_ms', 'mad_fragments', 'mad_gap_ms', 'mad_keep_ms', 'mad_line_chars', 'mad_lost_ms', 'mad_start_gap_ms', 'mad_visible_ms', 'mad_words', 'mean_characters', 'mean_cut_ms', 'mean_fragments', 'mean_gap_ms', 'mean_keep_ms', 'mean_line_chars', 'mean_lost_ms', 'mean_start_gap_ms', 'mean_visible_ms', 'mean_words', 'median_characters', 'median_cut_ms', 'median_fragments', 'median_gap_ms', 'median_keep_ms', 'median_line_chars', 'median_lost_ms', 'median_start_gap_ms', 'median_visible_ms', 'median_words', 'p90_characters', 'p90_cut_ms', 'p90_fragments', 'p90_gap_ms', 'p90_keep_ms', 'p90_line_chars', 'p90_lost_ms', 'p90_start_gap_ms', 'p90_visible_ms', 'p90_words', 'range_characters', 'range_cut_ms', 'range_fragments', 'range_gap_ms', 'range_keep_ms', 'range_line_chars', 'range_lost_ms', 'range_start_gap_ms', 'range_visible_ms', 'range_words', 'stdev_characters', 'stdev_cut_ms', 'stdev_fragments', 'stdev_gap_ms', 'stdev_keep_ms', 'stdev_line_chars', 'stdev_lost_ms', 'stdev_start_gap_ms', 'stdev_visible_ms', 'stdev_words'],
    "ceiling": ['count_characters', 'count_cut_ms', 'count_fragments', 'count_gap_ms', 'count_keep_ms', 'count_line_chars', 'count_lost_ms', 'count_start_gap_ms', 'count_visible_ms', 'count_words', 'mad_characters', 'mad_cut_ms', 'mad_fragments', 'mad_gap_ms', 'mad_keep_ms', 'mad_line_chars', 'mad_lost_ms', 'mad_start_gap_ms', 'mad_visible_ms', 'mad_words', 'mean_characters', 'mean_cut_ms', 'mean_fragments', 'mean_gap_ms', 'mean_keep_ms', 'mean_line_chars', 'mean_lost_ms', 'mean_start_gap_ms', 'mean_visible_ms', 'mean_words', 'median_characters', 'median_cut_ms', 'median_fragments', 'median_gap_ms', 'median_keep_ms', 'median_line_chars', 'median_lost_ms', 'median_start_gap_ms', 'median_visible_ms', 'median_words', 'p90_characters', 'p90_cut_ms', 'p90_fragments', 'p90_gap_ms', 'p90_keep_ms', 'p90_line_chars', 'p90_lost_ms', 'p90_start_gap_ms', 'p90_visible_ms', 'p90_words', 'range_characters', 'range_cut_ms', 'range_fragments', 'range_gap_ms', 'range_keep_ms', 'range_line_chars', 'range_lost_ms', 'range_start_gap_ms', 'range_visible_ms', 'range_words', 'stdev_characters', 'stdev_cut_ms', 'stdev_fragments', 'stdev_gap_ms', 'stdev_keep_ms', 'stdev_line_chars', 'stdev_lost_ms', 'stdev_start_gap_ms', 'stdev_visible_ms', 'stdev_words'],
}


PROFILE_METRICS = {
    "stdev_words",
    "stdev_visible_ms",
    "stdev_start_gap_ms",
    "stdev_lost_ms",
    "stdev_line_chars",
    "stdev_keep_ms",
    "stdev_gap_ms",
    "stdev_fragments",
    "stdev_cut_ms",
    "stdev_characters",
    "range_words",
    "range_visible_ms",
    "range_start_gap_ms",
    "range_lost_ms",
    "range_line_chars",
    "range_keep_ms",
    "range_gap_ms",
    "range_fragments",
    "range_cut_ms",
    "range_characters",
    "p90_words",
    "p90_visible_ms",
    "p90_start_gap_ms",
    "p90_lost_ms",
    "p90_line_chars",
    "p90_keep_ms",
    "p90_gap_ms",
    "p90_fragments",
    "p90_cut_ms",
    "p90_characters",
    "median_words",
    "median_visible_ms",
    "median_start_gap_ms",
    "median_lost_ms",
    "median_line_chars",
    "median_keep_ms",
    "median_gap_ms",
    "median_fragments",
    "median_cut_ms",
    "median_characters",
    "mean_words",
    "mean_visible_ms",
    "mean_start_gap_ms",
    "mean_lost_ms",
    "mean_line_chars",
    "mean_keep_ms",
    "mean_gap_ms",
    "mean_fragments",
    "mean_cut_ms",
    "mean_characters",
    "mad_words",
    "mad_visible_ms",
    "mad_start_gap_ms",
    "mad_lost_ms",
    "mad_line_chars",
    "mad_keep_ms",
    "mad_gap_ms",
    "mad_fragments",
    "mad_cut_ms",
    "mad_characters",
    "count_words",
    "count_visible_ms",
    "count_start_gap_ms",
    "count_lost_ms",
    "count_line_chars",
    "count_keep_ms",
    "count_gap_ms",
    "count_fragments",
    "count_cut_ms",
    "count_characters",
}


def profile_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Repeated profile field: {key}")
        obj[key] = value
    return obj


PROFILE_RULES = {
    "double-space",
    "tab",
    "nbsp",
    "zero-width",
    "replacement",
    "embedded-bom",
    "non-nfc",
    "bidi",
    "soft-hyphen",
    "controls",
    "line-indent",
    "line-tail",
    "duplicate-line",
    "three-lines",
    "arrow",
    "html-tag",
    "ass-tag",
    "entity",
    "punctuation-only",
    "unbalanced",
    "timestamp-text",
    "literal-break",
    "space-before-stop",
    "repeat-punctuation",
    "empty-brackets",
    "index-line",
    "vtt-header",
    "markup-break",
    "quote-pair",
    "speaker-only",
    "dash-only",
    "repeat-word",
}


PROFILE_WARN = {
    "double-space",
    "tab",
    "nbsp",
    "zero-width",
    "replacement",
    "embedded-bom",
    "non-nfc",
    "bidi",
    "soft-hyphen",
    "controls",
    "line-indent",
    "line-tail",
    "duplicate-line",
    "three-lines",
    "arrow",
    "html-tag",
    "ass-tag",
    "entity",
    "punctuation-only",
    "unbalanced",
    "timestamp-text",
    "literal-break",
    "space-before-stop",
    "repeat-punctuation",
    "empty-brackets",
    "index-line",
    "vtt-header",
    "markup-break",
    "quote-pair",
    "speaker-only",
    "dash-only",
    "repeat-word",
}


def audit_verdicts(counts, args):
    results = {}
    for key in sorted(set(args.budgets) | set(counts)):
        maximum = args.budgets.get(key, 0)
        status = "pass" if counts[key] <= maximum else "fail"
        if status == "fail" and key in args.warnings:
            status = "warn"
        results[key] = dict(actual=counts[key], maximum=maximum, status=status)
    return results


PROFILE_FLAGS = {
    "check-plan-loss",
    "check",
    "concurrency",
    "durations",
    "source-map",
    "seams",
    "coverage",
    "explain",
    "positions",
    "envelope",
    "summary",
    "compact",
}


def apply_profile(parser, args):
    from decimal import Decimal
    args.budgets = {}
    args.warnings = set()
    if args.profile is None:
        return
    try:
        data = json.loads(args.profile.read_text(encoding="utf-8-sig"),
                          object_pairs_hook=profile_object, parse_float=Decimal)
        if not isinstance(data, dict) or set(data) - {"schema", "tool", "metrics", "audit", "warn", "flags"}:
            raise ValueError("Unexpected profile structure")
        if type(data.get("schema")) is not int or data["schema"] != 1 or data.get("tool") != parser.prog:
            raise ValueError("Expected schema 1 and matching tool")
        flags = data.get("flags", [])
        if not isinstance(flags, list):
            raise ValueError("Expected flags array")
        seen = set()
        for flag in flags:
            if not isinstance(flag, str) or flag not in PROFILE_FLAGS or flag in seen:
                raise ValueError("Unsupported or duplicate profile option")
            seen.add(flag)
            setattr(args, flag.replace("-", "_"), True)
        budgets = data.get("audit", {})
        if not isinstance(budgets, dict):
            raise ValueError("Expected audit object")
        for rule, maximum in budgets.items():
            if rule not in PROFILE_RULES or type(maximum) is not int or maximum < 0:
                raise ValueError(f"Invalid audit allowance: {rule}")
            if "all" in args.audit or rule in args.audit:
                raise ValueError(f"Repeated CLI/profile rule: {rule}")
            args.budgets[rule] = maximum
        warnings = data.get("warn", [])
        if not isinstance(warnings, list):
            raise ValueError("Expected warn array")
        for rule in warnings:
            if (not isinstance(rule, str) or rule not in PROFILE_WARN or
                    rule not in budgets or rule in args.warnings):
                raise ValueError("Invalid or duplicate warning rule")
            args.warnings.add(rule)
        args.audit = args.audit + list(budgets)
        metrics = data.get("metrics", {})
        if not isinstance(metrics, dict):
            raise ValueError("Expected metrics object")
        args.metric = list(args.metric or [])
        for key, bounds in metrics.items():
            if key not in PROFILE_METRICS or not isinstance(bounds, dict):
                raise ValueError(f"Invalid profile metric: {key}")
            if key not in args.metric:
                args.metric.append(key)
            for kind, limit in bounds.items():
                if kind not in LIMITS or type(limit) not in (int, Decimal):
                    raise ValueError(f"Invalid bound for {key}")
                setattr(args, kind, getattr(args, kind) + [f"{key}={limit}"])
    except (OSError, ValueError, RecursionError, ArithmeticError) as error:
        parser.error(f"Invalid profile: {error}")


def parse_limits(parser, args):
    from decimal import Decimal, InvalidOperation

    limits = {}
    for kind, allowed in LIMITS.items():
        for spec in getattr(args, kind):
            key, sep, raw = spec.partition("=")
            if not sep or key not in allowed:
                parser.error(f"Unsupported --{kind} metric: {key}")
            if (kind, key) in limits:
                parser.error(f"Repeated --{kind} for {key}")
            try:
                value = Decimal(raw)
            except InvalidOperation:
                parser.error(f"Invalid limit for {key}")
            if not value.is_finite() or value < 0:
                parser.error("Expected a finite nonnegative limit")
            limits[kind, key] = value
    if limits:
        args.metric = list(dict.fromkeys((args.metric or []) + [key for _, key in limits]))
    for kind, key in limits:
        if kind == "floor" and limits[kind, key] > limits.get(("ceiling", key), Decimal("Infinity")):
            parser.error(f"Floor exceeds ceiling for {key}")
    return limits


def load_baseline(parser, args, limits):
    import math
    if bool(args.baseline) != bool(args.drift):
        parser.error("--drift and --baseline must be used together")
    if not args.drift:
        return {}
    try:
        report = json.loads(args.baseline.read_text(encoding="utf-8-sig"))
        if (not isinstance(report, dict) or report.get("tool") != parser.prog
                or type(report.get("schema")) is not int or report["schema"] != 1
                or not isinstance(report.get("data"), dict)):
            raise ValueError("Expected this tool's schema 1 envelope")
        values = report["data"].get("metrics")
        if not isinstance(values, dict):
            raise ValueError("Missing metrics in baseline")
        for kind, key in limits:
            if kind != "drift":
                continue
            x = values.get(key)
            if type(x) not in (int, float) or x < 0 or not math.isfinite(x):
                raise ValueError(f"Missing or invalid baseline value for {key}")
        return values
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        parser.error(str(error))


def evaluate_limits(limits, measurements, baseline):
    from decimal import Decimal

    results = []
    for (kind, key), bound in limits.items():
        actual = measurements[key]
        row = dict(kind=kind, metric=key, limit=str(bound), actual=actual)
        if actual is None:
            row["status"] = "unavailable"
        else:
            value = Decimal(str(actual))
            if kind == "drift":
                row["baseline"] = baseline[key]
                value = abs(value - Decimal(str(baseline[key])))
                row["absolute_change"] = str(value)
            passed = value >= bound if kind == "floor" else value <= bound
            row["status"] = "pass" if passed else "fail"
        results.append(row)
    return results


def insert_slots(parts, duration, length, *, padding=0, cuts=()):
    """All legal integer start times, compressed to inclusive intervals."""
    if length <= 0:
        raise ValueError("Insert duration must be positive")
    slots = []
    count = 0
    if padding < 0:
        raise ValueError("Padding must be nonnegative")
    boundaries = iter(sorted(set(cuts)))
    cut = next(boundaries, duration)
    for a, b in output_gaps(parts, duration):
        if a >= duration:
            break
        b = min(b, duration)
        while cut <= a:
            cut = next(boundaries, duration)
        while a < b:
            stop = min(b, cut)
            first, last = a + padding, stop - length - padding
            if first <= last:
                slots.append([first, last])
                count += last - first + 1
            a = stop
            if cut == stop:
                cut = next(boundaries, duration)
    return dict(duration_ms=length, starts_ms=slots, choices=count)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cueseam", description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--report", default="-", metavar="FILE",
                        help="Write JSON to a new UTF-8 file (default: - for stdout)")
    parser.add_argument("srt", type=Path)
    parser.add_argument("keep", type=Path, help="JSON list of [in_ms, out_ms] pairs")
    parser.add_argument("--srt-encoding", choices=("utf-8-sig", "utf-16", "cp1254"),
                        default="utf-8-sig", help="SRT input only, UTF-16 requires BOM")
    export = parser.add_mutually_exclusive_group()
    export.add_argument("--vtt", type=Path, help="Write a new plain-text WebVTT file")
    export.add_argument("--out", type=Path, help="Write a new SRT without overwriting files")
    parser.add_argument("--minimum", type=int, default=500, help="Short cue threshold (ms)")
    parser.add_argument("--check", action="store_true", help="Exit 1 for clips, splits or short cues")
    parser.add_argument("--max-shift", type=int, metavar="MS",
                        help="Maximum suggested motion per boundary in ms")
    parser.add_argument("--min-keep", type=int, default=1, metavar="MS",
                        help="Protect retained lengths up to MS (default 1)")
    parser.add_argument("--min-gap", type=int, default=1, metavar="MS",
                        help="Protect internal cut lengths up to MS (default 1)")
    parser.add_argument("--source-duration", type=int, metavar="MS",
                        help="Limit retained ranges and suggestions to known source duration")
    parser.add_argument("--check-plan-loss", action="store_true",
                        help="Compare cue durations and fail on any loss in the proposed plan")
    parser.add_argument("--max-cps", type=int, help="Fail on output above N characters/second")
    parser.add_argument("--max-lines", type=nonnegative, metavar="N",
                        help="Fail above N (lines)")
    parser.add_argument("--max-columns", type=nonnegative, metavar="N",
                        help="Fail above N (columns)")
    parser.add_argument("--max-duration-ms", type=nonnegative, metavar="N",
                        help="Fail above N (duration ms)")
    parser.add_argument("--max-overlap-ms", type=nonnegative, metavar="N",
                        help="Fail above N (overlap ms)")
    parser.add_argument("--max-removed", type=nonnegative, metavar="N",
                        help="Fail above N (removed)")
    parser.add_argument("--max-output", type=nonnegative, metavar="N",
                        help="Fail above N (output)")
    parser.add_argument("--max-fragments", type=nonnegative, metavar="N",
                        help="Fail above N (fragments)")
    parser.add_argument("--max-lost-ms", type=nonnegative, metavar="N",
                        help="Fail above N (lost ms)")
    parser.add_argument("--max-shift-total", type=nonnegative, metavar="N",
                        help="Fail above N (shift total)")
    parser.add_argument("--max-drift-ms", type=nonnegative, metavar="N",
                        help="Fail above N (drift ms)")
    parser.add_argument("--coverage", action="store_true", default=None,
                        help="Measure output time with and without subtitles")
    parser.add_argument("--top-gaps", type=nonnegative, metavar="N",
                        help="List N longest empty output spans in milliseconds")
    parser.add_argument("--seams", action="store_true", default=None,
                        help="Trace source cue numbers touching each join on the exported timeline")
    parser.add_argument("--source-map", action="store_true",
                        help="Map exported fragments to source times and cue numbers")
    parser.add_argument("--durations", action="store_true",
                        help="Summarize fragment durations in milliseconds")
    parser.add_argument("--top-cps", type=nonnegative, metavar="N",
                        help="Rank N output fragments by characters per second")
    parser.add_argument("--concurrency", action="store_true",
                        help="Measure maximum simultaneous subtitles and time with overlap")
    parser.add_argument("--compact", action="store_true",
                        help="Write JSON on one line without indentation")
    parser.add_argument("--summary", action="store_true",
                        help="Replace detailed JSON with counts and exit code")
    parser.add_argument("--envelope", action="store_true",
                        help="Wrap the report in a versioned object for CI")
    parser.add_argument("--metric", choices=METRICS, action="append", metavar="NAME",
                        help="Add a statistic, repeatable (see README for names)")
    parser.add_argument("--audit", action="append", choices=["all", *AUDITS], default=[],
                        help="Repeat to select checks, or use all. Exit 1 on matches")
    parser.add_argument("--explain", action="store_true", help="Add Turkish review notes for supported audit hits")
    parser.add_argument("--positions", action="store_true",
                        help="Include zero-based half-open code point spans in audit examples")
    parser.add_argument("--example", choices=EXAMPLES, action=ExampleAction,
                        metavar="RULE", help="Run a built-in positive and negative example")
    parser.add_argument("--catalog", action=CatalogAction, nargs=0,
                        help="List audit rules, advice and example availability as JSON")
    parser.add_argument("--self-test", action=SelfTestAction, nargs=0,
                        help="Check all built-in examples and list failed rules")
    parser.add_argument("--ceiling", action="append", default=[], metavar="METRIC=N",
                        help="Require an available metric at or below N (repeatable)")
    parser.add_argument("--floor", action="append", default=[], metavar="METRIC=N",
                        help="Require an available metric at or above N (repeatable)")
    parser.add_argument("--baseline", type=Path, help="Previous JSON envelope from this tool")
    parser.add_argument("--drift", action="append", default=[], metavar="METRIC=N",
                        help="Require absolute change from baseline at or below N")
    parser.add_argument("--profile-help", nargs=0, action=ProfileHelp,
                        help="List supported JSON profile settings and exit")
    parser.add_argument("--profile", type=Path, help="Read a schema 1 JSON profile")
    parser.add_argument("--insert-ms", type=nonnegative, help="Find caption-free start ranges for a positive duration")
    parser.add_argument("--insert-pad-ms", type=nonnegative, help="Clearance on each side of the insert")
    parser.add_argument("--stay-in-shot", action="store_true", help="Keep inserts within one retained range")
    args = parser.parse_args(argv)
    if (args.insert_pad_ms is not None or args.stay_in_shot) and args.insert_ms is None:
        parser.error("Insert options require --insert-ms")
    apply_profile(parser, args)
    limits = parse_limits(parser, args)
    baseline = load_baseline(parser, args, limits)
    checks = Audit(args.audit, args.explain, args.positions) if args.audit else None
    if args.max_cps is not None and args.max_cps < 1:
        parser.error("--max-cps must be positive")
    try:
        if args.minimum < 0:
            raise ValueError("Minimum must be nonnegative")
        cues = parse(args.srt.read_text(encoding=args.srt_encoding))
        keep = json.loads(args.keep.read_text(encoding="utf-8-sig"))
        if not isinstance(keep, list) or any(not isinstance(k, list) for k in keep):
            raise ValueError("Expected an array of pairs")
        review, parts = audit(cues, keep, args.minimum, args.max_shift,
                              min_keep=args.min_keep, min_gap=args.min_gap,
                              source_duration=args.source_duration)
        if args.max_cps is not None:
            review["fast_fragments"] = fast_fragments(cues, parts, args.max_cps)
        violations = {}
        loss = False
        if args.check_plan_loss:
            changes = plan_impact(cues, parts, review["plan"]["keep_ms"])
            review["plan_impact"] = changes
            loss = any(c["after_ms"] < c["before_ms"] for c in changes)
        if any(v is not None for v in (args.max_lines, args.max_columns,
                                       args.max_duration_ms, args.max_overlap_ms)):
            latest = 0
            for output, (i, part) in enumerate(parts, 1):
                if args.max_lines is not None:
                    value = len(part.text.splitlines())
                    if value > args.max_lines:
                        violations.setdefault("lines", []).append(
                            dict(cue=i, output=output, value=value))
                if args.max_columns is not None:
                    value = max(map(len, part.text.splitlines()), default=0)
                    if value > args.max_columns:
                        violations.setdefault("columns", []).append(
                            dict(cue=i, output=output, value=value))
                if args.max_duration_ms is not None:
                    value = part.end - part.start
                    if value > args.max_duration_ms:
                        violations.setdefault("duration_ms", []).append(
                            dict(cue=i, output=output, value=value))
                if args.max_overlap_ms is not None:
                    value = min(part.end - part.start, max(0, latest - part.start))
                    if value > args.max_overlap_ms:
                        violations.setdefault("overlap_ms", []).append(
                            dict(cue=i, output=output, value=value))
                latest = max(latest, part.end)
        if args.max_removed is not None:
            value = len(cues) - len({i for i, _ in parts})
            if value > args.max_removed:
                violations["removed"] = value
        if args.max_output is not None:
            value = len(parts)
            if value > args.max_output:
                violations["output"] = value
        if args.max_fragments is not None:
            for i, value in sorted(Counter(i for i, _ in parts).items()):
                if value > args.max_fragments:
                    violations.setdefault("fragments", []).append(dict(cue=i, value=value))
        if args.max_lost_ms is not None:
            for event in review["events"]:
                if event["lost_ms"] > args.max_lost_ms:
                    violations.setdefault("lost_ms", []).append(
                        dict(cue=event["cue"], value=event["lost_ms"]))
        if args.max_shift_total is not None:
            value = review["plan"]["total_shift_ms"]
            if value > args.max_shift_total:
                violations["shift_total"] = value
        if args.max_drift_ms is not None:
            value = abs(review["plan"]["duration_delta_ms"])
            if value > args.max_drift_ms:
                violations["drift_ms"] = value
        if violations:
            review["violations"] = violations
        if args.coverage:
            review["coverage"] = coverage(parts, review["duration_ms"])
        if args.top_gaps is not None:
            review["top_gaps"] = top_gaps(parts, review["duration_ms"], args.top_gaps)
        if args.seams:
            review["seams"] = seams(parts, keep)
        if args.source_map:
            review["source_map"] = source_map(parts, keep)
        if args.durations:
            review["durations"] = durations(parts)
        if args.top_cps is not None:
            review["top_cps"] = top_cps(cues, parts, args.top_cps)
        if args.concurrency:
            review["concurrency"] = concurrency(parts)
        extra = (args.out, render(parts)) if args.out else None
        if args.vtt:
            extra = (args.vtt, render_vtt(parts))
        risky = not parts or any(set(e["flags"]) - {"removed"} for e in review["events"])
        status = int(bool(violations) or bool(review.get("fast_fragments")) or loss or (args.check and risky))
        if args.metric:
            measurements = measure(args.metric, cues, parts, keep, review)
        if checks:
            for number, cue in enumerate(cues, 1):
                checks.check(cue.text, cue=number)
        decisions = audit_verdicts(checks.counts, args) if checks else {}
        if any(item["status"] == "fail" for item in decisions.values()):
            status = 1
        if limits:
            verdicts = evaluate_limits(limits, measurements, baseline)
            if any(r["status"] != "pass" for r in verdicts):
                status = 1
        if args.summary:
            review = summarize(review, status)
        if args.insert_ms is not None:
            cuts = [item["output_ms"] for item in seams([], keep)] if args.stay_in_shot else []
            review["insert_slots"] = insert_slots(parts, review["duration_ms"], args.insert_ms,
                                                  padding=args.insert_pad_ms or 0, cuts=cuts)
        if args.metric:
            review["metrics"] = measurements
        if checks:
            review["audit"] = checks.report(args.summary)
        if limits:
            review["limits"] = verdicts
        if args.budgets:
            review["audit"]["verdicts"] = decisions
        if args.envelope:
            review = dict(schema=1, tool="cueseam", version=__version__, exit_code=status,
                          mode="summary" if args.summary else "detail", data=review)
        _write_outputs(review, args.report, extra, compact=args.compact)
        return status
    except (OSError, ValueError, RecursionError) as error:
        print(f"cueseam: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
