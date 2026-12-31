"""Reproducible synthetic test. Run from the CueSeam source directory."""
import statistics
import time
import cueseam as cs


def run(count, repeats=3):
    cues = [cs.Cue(10*i, 10*i+6, "caption") for i in range(count)]
    spans = [(10*i+1, 10*i+8) for i in range(count)]
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        report, parts = cs.audit(cues, spans)
        samples.append(time.perf_counter() - start)
        assert len(parts) == len(report["edges"]) == count
        assert all(e["suggested_ms"] == 10*i for i, e in enumerate(report["edges"]))
        del report, parts
    print(count, "median seconds", round(statistics.median(samples), 5))


if __name__ == "__main__":
    run(1000)
    run(50000)
