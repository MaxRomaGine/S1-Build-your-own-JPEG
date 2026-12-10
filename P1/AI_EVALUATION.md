# P2 agent evaluation

## First task

The user asked Codex to start P2 from the S2 repository and do the implementation work. The first task was to add a converter for VP8, VP9, H.265 and AV1. Codex updated the project context and implemented the converter in the existing FastAPI and FFmpeg services. The first live API run returned HTTP 200 for each codec on the 20-second Big Buck Bunny fixture. The original 83 tests remained green.

## Benchmark verification

The first VMAF attempt produced 481 score rows for a 480-frame fixture. The verification assertion caught the mismatch. The retry encoded all files in the same Docker environment, scored them with macOS FFmpeg, and aligned both timelines to 24 fps and 480 frames. The retry produced 480 score rows for each codec. The metrics are based on that run.

## Preview verification

The first standalone HTTP verification script tried to import an HTTP client package absent from the API container. The retry used Python's standard library and verified the Studio page, preview creation, both rendition playlists and all ten segments. Safari then played the HLS preview and switched from Auto to 120p.

## Refactor verification

The duplicated API code for the motion and histogram routes was extracted into a shared helper. Both snapshots passed the same 86 tests. Coverage, cloc and Radon results are recorded in the [P2 report](P2.md#8-refactor).
