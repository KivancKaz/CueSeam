# CueSeam v0.652.0

Release of the verified round-53 snapshot (53 development rounds).

## Changes

- Use --near-ms 2500 with --insert-ms to select the nearest legal title start. Ties choose the earlier time. A null start means no slot fits.
- Use --direction before or --direction after with --near-ms to restrict starts to one side of the requested time. The exact requested time is allowed on both sides.
- Set --max-insert-shift-ms with --near-ms to reject distant starts. A rejected suggestion includes rejected_start_ms and reason shift_limit.
- Add --insert-fps 30000/1001 or an integer to --near-ms for a zero-based frame index. Eligibility uses exact frame time before millisecond rounding.
- Nearest title suggestions include source_spans mapping the millisecond title interval to its retained source segments. End times are exclusive.
- Use --max-crossings N with --insert-ms to bound cuts strictly inside a title. Padding applies to cue gaps. Use --stay-in-shot separately for padded shot boundaries.
- With --stay-in-shot, --cut-buffer-ms controls clearance around internal cuts independently of --insert-pad-ms at cue and timeline boundaries.
- A failed nearest suggestion reports no_space, direction, frame_grid or shift_limit in reason.
- Use --top-windows N with --near-ms for up to 50 suggestions, one per legal interval. Ranking uses exact frame distances and earlier ties.
- Ranked windows include movement.earlier and movement.later in milliseconds or whole frames, constrained by direction and shift limit.
- Use --near-source-ms instead of --near-ms to project a retained source point to the output timeline. Removed points are rejected.
- With --near-source-ms use --snap-source before, after or nearest to relocate a removed anchor. source_adjustment_ms is separate from output shift constraints.
- Use --snap-limit-ms with --snap-source to reject excessive source relocation before placing a title. The output shift limit remains independent.
- Source requests include source_displacement with the final source start, signed shift and cut_delta_ms attributable to removed footage.
- Each ranked window carries source_spans and, for source requests, its own displacement and anchor metadata.
- Use --source-window START END with --insert-ms to keep the entire millisecond title inside a half-open source range, even across edits.
- Source windows report window_retained_ms. Failure reasons distinguish source_removed, source_short and source_conflict from a globally empty timeline.
- Use --longest-insert alongside --insert-ms for the longest feasible duration and earliest start under gap, padding, crossing and source constraints. This precedes frame alignment and near-time filters.
- Use --require-insert for exit 1 if insertion constraints or the requested nearest selection cannot be satisfied.
- Repeat --reserve-ms START END to exclude half-open output ranges from insertion suggestions and longest-duration searches. Touching a boundary is allowed.
- reservation_impact lists excluded legal starts as inclusive ranges and counts overlapping reservations once.
- Use --start-slack-ms N to require N milliseconds of legal movement on either side before applying frame or near-time preferences.
- Use --pack-gap-ms N with --insert-ms to maximize equal-length titles separated by at least N ms. Runs encode first start and count using stride_ms. This is a millisecond plan before frame and near-time preferences.
- Combine --pack-gap-ms with --insert-fps to align every title to a frame. Runs use start_frame and stride_frames. Exact rational times enforce separation.
- Use --require-titles N with --pack-gap-ms to fail with exit 1 if packing falls short. The plan includes required and shortfall. --require-insert may separately require a nearby suggestion.
- Use --pack-page OFFSET LIMIT with --pack-gap-ms for up to 1000 individual starts. Offsets are zero-based, title numbers are one-based. Frame plans preserve frame indices.
- Add --pack-ends to --pack-page for exclusive ends. Frame durations round up independently of the gap. Check available space for the rounded tail.
- Use --whole-frames with --insert-fps and --pack-gap-ms to reserve the rounded-up duration and gap separately and trim legal starts for the rounded tail.
- Whole-frame plans report capacity losses from start alignment separately from rounded duration and gap.
- Failed --require-titles plans include suggested_gap_ms, the largest feasible integer gap within the request, or null when impossible. The gate still fails and the plan does not change.
- With --longest-insert and a missed --require-titles quota, suggested_duration_ms is the longest feasible duration up to the requested value at the original gap. Null means infeasible.
- When --pack-page is active, failed quota checks show paged alternatives for each feasible suggestion separately, using the original offset and limit.
- A missed title quota reports first_constraint, testing available space, separation, frame alignment and rounded frame fit in that order.
- Packing with --max-cps reports max_title_chars and, when a shorter duration is suggested, shortened_max_chars. Budgets round down using nominal milliseconds.
- --title-text with --max-cps and --pack-gap-ms previews minimum reading duration and additional milliseconds needed. It ignores CR/LF, omits title text from the result and does not set exit status.
- When --longest-insert suggests shortening a title, --title-text and --max-cps report shortened_title_fit, including the extra reading time needed.
- For --require-titles and --title-text, an unreadable or undersized plan offers readable_alternative at the minimum readable duration and largest feasible gap up to the request. Null means infeasible.
- --require-readable requires a nonblank --title-text, sufficient nominal reading time at --max-cps, and a packed start. Other selected conditions remain active.
- Title layout reports one-based wide_lines and maximum code-point width. --require-readable enforces --max-lines and --max-columns on the title alongside existing subtitle checks.
- A single overlong title line gets a suggested_break when two lines are allowed. Offset is the zero-based space to replace. Unbreakable titles yield null.
- break_preview measures the suggested line break at the original duration and reading speed without changing the gate or including the text.
- reading_by_line shows cumulative milliseconds per title line, with empty lines costing zero. Only cumulative totals round up.
- reading_cutoff points to the first unreadable character at the requested speed, with one-based line and column numbers. Null means the text fits.
- word_budget counts complete and remaining whitespace-separated words at the requested reading speed. Line endings do not consume the character budget.
- --title-wpm N adds a whitespace-word speed ceiling alongside --max-cps. The readable gate and duration suggestion honor both. Word counts depend on whitespace and may not fit all languages.
- shortened_word_budget applies the same --title-wpm ceiling to the proposed shorter duration, leaving the requested plan unchanged.
- Readable alternatives honor a validated line-break preview and both reading-time limits, returning its break offset when needed.
- Readable alternatives include both suggested line lengths and safely handle an unavailable break preview.
- Title reading duration consistently excludes all line separators recognized by the existing layout and word analysis.
- Balanced title breaks can replace a run of ordinary spaces, report the exact replacement span, and correctly preview reading time.
- Titles that cannot fit two lines can suggest an exact multi-line whole-word wrap and use that preview for reading capacity.
- Wrap overwide lines in existing multiline titles while preserving original line breaks, offsets and the overall line-count limit.
- Report the smallest title column limit reachable by wrapping without removing existing line breaks, or null if the line limit is impossible.

## Verification

- 1258 tests passed again on the release snapshot.
- Original local snapshot: `fefc3c8ace2bcb070aea94ab3271569f4f2c50b1`.
- MIT license.
