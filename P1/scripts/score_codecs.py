"""Score the four Docker benchmark outputs with a host FFmpeg that has libvmaf."""

import argparse
import json
from pathlib import Path
import subprocess


CODECS = {"vp8": "webm", "vp9": "webm", "h265": "mp4", "av1": "mp4"}


def score(reference, encodes, ffmpeg):
    filters = subprocess.check_output([ffmpeg, "-hide_banner", "-filters"], text=True)
    if not any(" libvmaf " in line for line in filters.splitlines()):
        raise SystemExit("Install or select an FFmpeg build with the libvmaf filter.")

    results = json.loads((encodes / "encode.json").read_text())
    for row in results:
        codec = row["codec"]
        video = encodes / f"{codec}.{CODECS[codec]}"
        report = f"{codec}-vmaf.json"
        graph = (
            "[0:v]settb=AVTB,setpts=PTS-STARTPTS,fps=24,trim=end_frame=480[encoded];"
            "[1:v]settb=AVTB,setpts=PTS-STARTPTS,fps=24,trim=end_frame=480[reference];"
            f"[encoded][reference]libvmaf=log_fmt=json:log_path={report}"
        )
        subprocess.run(
            [ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(video), "-i",
             str(reference), "-lavfi", graph, "-an", "-f", "null", "-"],
            cwd=encodes,
            check=True,
        )
        metrics = json.loads((encodes / report).read_text())
        if len(metrics["frames"]) != 480:
            raise SystemExit(f"{codec}: expected exactly 480 scored frames.")
        row["vmaf_mean"] = round(metrics["pooled_metrics"]["vmaf"]["mean"], 3)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("encodes", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    options = parser.parse_args()
    print(json.dumps(score(options.reference.resolve(), options.encodes.resolve(), options.ffmpeg), indent=2))


if __name__ == "__main__":
    main()
