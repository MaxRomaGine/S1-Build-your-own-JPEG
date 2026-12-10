"""Encode and time the four codec variants inside the FFmpeg service image."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from server import VIDEO_CODECS, transcode_video


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for codec, (_, _, extension, _) in VIDEO_CODECS.items():
        video = options.output / f"{codec}.{extension}"
        start = perf_counter()
        transcode_video(options.reference, video, codec, 250)
        rows.append({
            "codec": codec,
            "encode_seconds": round(perf_counter() - start, 3),
            "file_size_bytes": video.stat().st_size,
        })
    (options.output / "encode.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
