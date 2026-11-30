# VoxStitch

Terminal UI (Textual + Python) for editing multi-speaker podcast audio with a
timeline of distinct speakers. The core promise: **seamless editing** — cuts,
moves, and replacements must not produce audible jumps; timings stay correct
after every edit.

## What this project is

- A TUI (not a web app) for podcast producers who edit by script.
- Timeline model: multiple speaker tracks, segments with exact sample-accurate
  boundaries, reordering/deleting/inserting segments.
- Every edit re-flows the timeline and recomputes downstream timings.
- Seam quality is a first-class requirement: crossfades, silence-padding
  rules, and beat/energy-aware cut points are part of the domain, not polish.

## Stack decisions

- **Python 3.12+**, package manager: `uv`.
- **Textual** for the TUI (widgets, key bindings, reactive timeline view).
- **Audio core**: `soundfile`/`numpy` for sample-accurate ops; `pydub` only for
  format conversion if needed. Work internally on one canonical format
  (48 kHz / stereo / float32) and convert only at import/export.
- **Generative repair**: VoiceCraft via the **Replicate API** for speech
  inpainting (replace/retime words in a segment with the same speaker's
  voice). Used when a cut cannot be made seamless by crossfade alone.
- Local GPU (AMD RX 7800 XT 12 GB, ROCm) is available, but do not build local
  inference into the app — remote Replicate runs keep the TUI responsive and
  reproducible.

## Conventions

- Editing operations live in a pure-Python core module (`voxstitch/timeline/`)
  with no Textual imports, so scripts can perform the same edits as the TUI.
  The TUI is a view + controller over that core; never put audio math inside
  widget code.
- All timing math is in samples, not seconds; convert only at the edges
  (UI display, Replicate calls, export).
- Crossfades are rendered only at export/save time — the timeline stores edit
  intent (cut points, fade curve, duration), not baked audio. "Save" bakes a
  fresh render so edits stay non-destructive and re-editable.
- Speaker identity is a stable ID (per file), with a display name and color
  used by the TUI.

## Commands

```bash
uv sync                 # install deps
uv run textual run voxstitch.app:VoxStitchApp   # run the TUI
uv run pytest           # tests (timeline math + render pipeline)
uv run ruff check .     # lint
uv run ruff format .    # format
```

## Testing priorities

- Timing invariants: any sequence of edits keeps segment boundaries
  consistent and downstream offsets correct (property-style tests).
- Seam rendering: crossfade math produces no clicks (zero discontinuity at
  splice points); test with synthetic sine segments.
- Replicate client: mocked HTTP; never call the real API in tests.

## Notes

- The user edits podcasts with multiple distinct speakers on different
  timelines; speaker separation/labeling of source audio is assumed
  pre-computed (e.g., from a diarization step) — VoxStitch consumes labeled
  segments, it does not do diarization itself (for now).
- Replicate API token comes from `REPLICATE_API_TOKEN` in the environment;
  never hardcode or log it.
