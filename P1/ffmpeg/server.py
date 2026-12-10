
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import subprocess
import json
import tempfile
from zipfile import ZipFile
import re
import math
from fractions import Fraction


# Maximum upload size: 25 MB.
MAX_FILE_SIZE = 25 * 1024 * 1024
MAX_VIDEO_FILE_SIZE = 100 * 1024 * 1024

def run_ffmpeg(command):
    """Execute an FFmpeg command and report errors."""
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )

# VP8 and VP9 use WebM with Opus. HEVC and AV1 use MP4 with AAC.
VIDEO_CODECS = {
    "vp8": ("libvpx", "libopus", "webm", ["-deadline", "good", "-cpu-used", "4"]),
    "vp9": ("libvpx-vp9", "libopus", "webm", ["-deadline", "good", "-cpu-used", "4"]),
    "h265": ("libx265", "aac", "mp4", ["-preset", "fast", "-tag:v", "hvc1"]),
    "av1": ("libaom-av1", "aac", "mp4", ["-cpu-used", "6"]),
}


def transcode_video(source, destination, codec, bitrate_kbps):
    """Encode the first video stream and optionally the first audio stream."""
    encoder, audio, extension, options = VIDEO_CODECS[codec]
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source),
        "-map", "0:V:0", "-map", "0:a:0?", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-pix_fmt", "yuv420p", "-c:v", encoder, "-b:v", f"{bitrate_kbps}k",
        *options, "-c:a", audio,
    ]
    if extension == "mp4":
        command += ["-movflags", "+faststart"]
    subprocess.run([*command, str(destination)], check=True, capture_output=True, timeout=300)


# Height, target video bitrate in kb/s. The lower rungs also support small inputs.
ENCODING_LADDER = ((1080, 4500), (720, 2400), (480, 1200), (360, 700), (180, 300), (120, 150))


def package_hls(source, directory):
    """Build aligned, H.264/AAC HLS renditions and return a ZIP archive."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
         "-of", "json", str(source)],
        capture_output=True, check=True, timeout=30,
    )
    streams = json.loads(probe.stdout)["streams"]
    height = next((stream["height"] for stream in streams if stream["codec_type"] == "video"), 0)
    if height < 2:
        raise ValueError("No supported video stream found.")
    audio = any(stream["codec_type"] == "audio" for stream in streams)
    rungs = [(rung, rate) for rung, rate in ENCODING_LADDER if rung <= height]
    if not rungs or height < 360 and height != rungs[0][0]:
        rungs.insert(0, (height // 2 * 2, 400))

    command = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source)]
    variants = []
    for index, (rung, rate) in enumerate(rungs):
        command += [
            "-map", "0:V:0", f"-filter:v:{index}", f"scale=-2:{rung}",
            f"-b:v:{index}", f"{rate}k", f"-maxrate:v:{index}", f"{rate}k",
            f"-bufsize:v:{index}", f"{rate * 2}k",
        ]
        variant = f"v:{index}"
        if audio:
            command += ["-map", "0:a:0"]
            variant += f",a:{index}"
        variants.append(variant)

    command += [
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-force_key_frames", "expr:gte(t,n_forced*4)", "-sc_threshold", "0",
        "-c:a", "aac", "-b:a", "96k", "-f", "hls", "-hls_time", "4",
        "-hls_playlist_type", "vod", "-hls_flags", "independent_segments",
        "-master_pl_name", "master.m3u8", "-var_stream_map", " ".join(variants),
        "-hls_segment_filename", "variant_%v_%04d.ts", "variant_%v.m3u8",
    ]
    subprocess.run(command, cwd=directory, check=True, capture_output=True, timeout=270)
    archive = directory / "ladder.zip"
    with ZipFile(archive, "w") as bundle:
        for path in sorted(directory.iterdir()):
            if path.suffix in (".m3u8", ".ts"):
                bundle.write(path, path.name)
    return archive


def resize_video(source, destination, width, height):
    """Resize a video using FFmpeg."""
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", str(source),
        "-vf", f"scale={width}:{height}",
        "-c:v", "libx264",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(destination),
    ]

    run_ffmpeg(command)

    return destination

def change_video_chroma(source, destination, subsampling):
    """Change the chroma subsampling of a video using FFmpeg."""

    pixel_formats = {
        "444": "yuv444p",
        "422": "yuv422p",
        "420": "yuv420p",
    }

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", str(source),
        "-c:v", "libx264",
        "-pix_fmt", pixel_formats[subsampling],
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(destination),
    ]

    run_ffmpeg(command)

    return destination


def get_video_metadata(source):
    """Extract technical video metadata using ffprobe."""

    command = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries",
        "stream=codec_name,profile,width,height,bit_rate,"
        "avg_frame_rate,r_frame_rate,pix_fmt:"
        "format=duration,bit_rate",
        "-of", "json",
        str(source),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )

    probe_data = json.loads(result.stdout)

    streams = probe_data.get("streams", [])

    if not streams:
        raise ValueError("No video stream found.")

    stream = streams[0]
    video_format = probe_data.get("format", {})

    # Prefer the average frame rate, falling back to the nominal rate.
    frame_rate = (
        stream.get("avg_frame_rate")
        or stream.get("r_frame_rate")
    )

    try:
        frame_rate = float(Fraction(frame_rate)) if frame_rate else None
    except (ValueError, ZeroDivisionError):
        frame_rate = None

    # Prefer the video stream bitrate, falling back to the container bitrate.
    bitrate = stream.get("bit_rate") or video_format.get("bit_rate")

    return {
        "codec": stream.get("codec_name"),
        "profile": stream.get("profile"),
        "width": stream.get("width"),
        "height": stream.get("height"),
        "bitrate": int(bitrate) if bitrate else None,
        "frame_rate": frame_rate,
        "pixel_format": stream.get("pix_fmt"),
        "duration": float(video_format["duration"])
        if video_format.get("duration") else None,
    }

def get_video_tracks(source):
    """Count the tracks of a video and identify their codecs."""

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "stream=index,codec_type,codec_name",
        "-of", "json",
        str(source),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )

    data = json.loads(result.stdout)
    tracks = data.get("streams", [])

    return {
        "track_count": len(tracks),
        "tracks": tracks,
    }


def visualize_video_motion(source, destination):
    """Draw decoded block boundaries and motion vectors on the video."""
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-flags2", "+export_mvs",
        "-export_side_data", "+venc_params",
        "-i", str(source),
        "-map", "0:v:0",
        "-vf", "codecview=mv=pf+bf+bb:block=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
        str(destination),
    ]
    subprocess.run(command, capture_output=True, text=True,
                   check=True, timeout=240)


def generate_video_histogram(source, destination):
    """Generate stacked Y, U and V histograms for each video frame."""
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source),
        "-map", "0:v:0",
        "-vf", "format=yuv444p,histogram=display_mode=stack:components=7:levels_mode=linear",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
        str(destination),
    ]
    subprocess.run(command, capture_output=True, text=True,
                   check=True, timeout=240)


def get_video_gop(source):
    """Return frame types and encoded packet sizes in display order."""
    command = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_frames",
        "-show_entries", "frame=pict_type,pkt_size",
        "-of", "json", str(source),
    ]
    result = subprocess.run(
        command, capture_output=True, text=True,
        check=True, timeout=120,
    )
    data = json.loads(result.stdout)
    frames = []
    counts = {"I": 0, "P": 0, "B": 0}

    for index, frame in enumerate(data.get("frames", [])):
        frame_type = frame.get("pict_type")
        size = frame.get("pkt_size")
        if not frame_type or size is None or size == "N/A":
            raise ValueError("Frame type or packet size is unavailable.")

        frames.append({
            "index": index,
            "type": frame_type,
            "size_bytes": int(size),
        })
        counts[frame_type] = counts.get(frame_type, 0) + 1

    if not frames:
        raise ValueError("No video frames found.")

    return {
        "frame_count": len(frames),
        "frame_counts": counts,
        "file_size_bytes": Path(source).stat().st_size,
        "frames": frames,
    }


def create_video_container(source, destination):
    """Create a 20-second MP4 with three audio versions."""

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", str(source),

        # Video stream
        "-map", "0:v:0",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-pix_fmt", "yuv420p",

        # Map the original audio three times
        "-map", "0:a:0",
        "-map", "0:a:0",
        "-map", "0:a:0",

        # Audio track 1: AAC mono
        "-c:a:0", "aac",
        "-ac:a:0", "1",
        "-b:a:0", "96k",

        # Audio track 2: MP3 stereo
        "-c:a:1", "libmp3lame",
        "-ac:a:1", "2",
        "-b:a:1", "96k",

        # Audio track 3: AC3 stereo
        "-c:a:2", "ac3",
        "-ac:a:2", "2",
        "-b:a:2", "192k",

        # Limit the complete output to 20 seconds
        "-t", "20",

        "-movflags", "+faststart",
        str(destination),
    ]

    run_ffmpeg(command)

    return destination


def encode_image(source, destination, codec, quality):
    """
    Encode an image using the requested codec and quality.

    JPEG uses FFmpeg's qscale range (2-31).
    JPEG2000 uses the quality values explored in S1.
    """
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", str(source),
        "-frames:v", "1",
    ]

    if codec == "jpeg2000":
        command.extend(["-c:v", "jpeg2000"])

    command.extend([
        "-q:v", str(quality),
        "-pix_fmt", "gray",
        str(destination),
    ])

    run_ffmpeg(command)

    return destination.stat().st_size


def calculate_metrics(original, compressed):
    """Calculate PSNR and SSIM using FFmpeg."""
    results = {}

    for metric in ("psnr", "ssim"):
        command = [
            "ffmpeg",
            "-hide_banner",
            "-i", str(original),
            "-i", str(compressed),
            "-filter_complex", metric,
            "-f", "null",
            "-",
        ]

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )

        if metric == "psnr":
            pattern = r"average:([\d.]+|inf)"
        else:
            pattern = r"All:([\d.]+)"

        match = re.search(pattern, process.stderr)

        if match is None:
            raise RuntimeError(
                f"FFmpeg did not return {metric}."
            )

        value = float(match.group(1))

        results[metric] = (
            None if not math.isfinite(value) else value
        )

    return results


def find_best_encoding(original, target_size, codec, folder):
    """
    Try different quality values and select the encoding
    whose file size is closest to the target.
    """
    if codec == "mjpeg":
        qualities = range(2, 32)
        extension = ".jpg"
    else:
        qualities = (50, 60, 70, 80, 90, 100)        
        extension = ".jp2"

    best_result = None

    for quality in qualities:
        output = folder / f"{codec}_{quality}{extension}"

        try:
            size = encode_image(
                original,
                output,
                codec,
                quality,
            )
            
        except subprocess.CalledProcessError:
            continue

        difference = abs(size - target_size)

        if best_result is None or difference < best_result["difference"]:
            best_result = {
                "file": output,
                "size": size,
                "quality": quality,
                "difference": difference,
            }

    if best_result is None:
        raise RuntimeError(
            f"Could not encode image using {codec}."
        )

    metrics = calculate_metrics(
        original,
        best_result["file"],
    )

    
    return {
        "file_size_bytes": best_result["size"],
        "target_size_difference_bytes": best_result["difference"],
        "target_size_reached": best_result["size"] == target_size,
        "quality": best_result["quality"],
        "psnr": metrics["psnr"],
        "ssim": metrics["ssim"],
    }



class FFmpegHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        """Send a JSON HTTP response."""
        body = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/json",
        )
        self.send_header(
            "Content-Length",
            str(len(body)),
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            response = {
                "status": "ok",
                "ffmpeg": subprocess.run(
                    ["ffmpeg", "-version"],
                    capture_output=True,
                    text=True,
                ).stdout.splitlines()[0],
            }

            self.send_json(200, response)

        else:
            self.send_json(404, {"error": "Not found"})

    def handle_video_resize(self, parsed_url):
        """Resize an uploaded video and return the resulting MP4."""
        try:
            parameters = parse_qs(parsed_url.query)

            width = int(parameters.get("width", ["0"])[0])
            height = int(parameters.get("height", ["0"])[0])

            if not (1 <= width <= 3840 and 1 <= height <= 2160):
                self.send_json(
                    400,
                    {"error": "Invalid video dimensions."},
                )
                return

            if width % 2 != 0 or height % 2 != 0:
                self.send_json(
                    400,
                    {"error": "Width and height must be even numbers."},
                )
                return

            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                folder = Path(temp_dir)

                input_file = folder / "input.mp4"
                output_file = folder / "resized.mp4"

                input_file.write_bytes(video_data)

                resize_video(
                    input_file,
                    output_file,
                    width,
                    height,
                )

                output_data = output_file.read_bytes()

            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(output_data)))
            self.send_header(
                "Content-Disposition",
                'attachment; filename="resized_video.mp4"',
            )
            self.end_headers()
            self.wfile.write(output_data)

        except ValueError:
            self.send_json(400, {"error": "Width and height must be integers."})

        except subprocess.CalledProcessError:
            self.send_json(400, {"error": "FFmpeg could not process the video."})

        except Exception:
            self.send_json(500, {"error": "Video resizing failed."})

    def handle_video_chroma(self, parsed_url):
        """Change the chroma subsampling of an uploaded video."""
        try:
            parameters = parse_qs(parsed_url.query)
            subsampling = parameters.get("subsampling", [""])[0]

            if subsampling not in ("444", "422", "420"):
                self.send_json(
                    400,
                    {"error": "Subsampling must be 444, 422 or 420."},
                )
                return

            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                folder = Path(temp_dir)
                input_file = folder / "input.mp4"
                output_file = folder / f"chroma_{subsampling}.mp4"

                input_file.write_bytes(video_data)

                change_video_chroma(
                    input_file,
                    output_file,
                    subsampling,
                )

                output_data = output_file.read_bytes()

            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(output_data)))
            self.send_header(
                "Content-Disposition",
                f'attachment; filename="video_{subsampling}.mp4"',
            )
            self.end_headers()
            self.wfile.write(output_data)

        except subprocess.CalledProcessError:
            self.send_json(
                400,
                {"error": "FFmpeg could not process the video."},
            )

        except Exception:
            self.send_json(
                500,
                {"error": "Video chroma conversion failed."},
            )
    
    def handle_video_info(self, parsed_url):
        """Extract metadata from an uploaded video."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                input_file = Path(temp_dir) / "input.mp4"
                input_file.write_bytes(video_data)

                metadata = get_video_metadata(input_file)

            self.send_json(200, metadata)

        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})

        except subprocess.CalledProcessError:
            self.send_json(
                400,
                {"error": "FFprobe could not process the video."},
            )

        except Exception:
            self.send_json(
                500,
                {"error": "Video metadata extraction failed."},
            )

    def handle_video_container(self, parsed_url):
        """Create a 20-second MP4 containing three audio tracks."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                folder = Path(temp_dir)
                input_file = folder / "input.mp4"
                output_file = folder / "bbb_20s.mp4"

                input_file.write_bytes(video_data)

                create_video_container(input_file, output_file)

                output_data = output_file.read_bytes()

            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(output_data)))
            self.send_header(
                "Content-Disposition",
                'attachment; filename="bbb_20s.mp4"',
            )
            self.end_headers()
            self.wfile.write(output_data)

        except subprocess.CalledProcessError:
            self.send_json(
                400,
                {"error": "FFmpeg could not create the video container."},
            )

        except Exception:
            self.send_json(
                500,
                {"error": "Video container creation failed."},
            )


    def handle_video_motion(self, parsed_url):
        """Return an MP4 with block and motion vector overlays."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                folder = Path(temp_dir)
                input_file = folder / "input.mp4"
                output_file = folder / "bbb_motion.mp4"

                input_file.write_bytes(video_data)

                visualize_video_motion(input_file, output_file)

                output_data = output_file.read_bytes()

            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(output_data)))
            self.send_header(
                "Content-Disposition",
                'attachment; filename="bbb_motion.mp4"',
            )
            self.end_headers()
            self.wfile.write(output_data)

        except subprocess.CalledProcessError:
            self.send_json(
                400,
                {"error": "FFmpeg could not visualize video motion."},
            )

        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "FFmpeg timed out."})

        except ValueError:
            self.send_json(400, {"error": "Invalid content length."})

        except Exception:
            self.send_json(
                500,
                {"error": "Motion visualization failed."},
            )


    def handle_video_histogram(self, parsed_url):
        """Return an MP4 showing the YUV histogram."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                folder = Path(temp_dir)
                input_file = folder / "input.mp4"
                output_file = folder / "bbb_histogram.mp4"

                input_file.write_bytes(video_data)

                generate_video_histogram(input_file, output_file)

                output_data = output_file.read_bytes()

            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(output_data)))
            self.send_header(
                "Content-Disposition",
                'attachment; filename="bbb_histogram.mp4"',
            )
            self.end_headers()
            self.wfile.write(output_data)

        except subprocess.CalledProcessError:
            self.send_json(
                400,
                {"error": "FFmpeg could not generate the YUV histogram."},
            )

        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "FFmpeg timed out."})

        except ValueError:
            self.send_json(400, {"error": "Invalid content length."})

        except Exception:
            self.send_json(
                500,
                {"error": "Histogram generation failed."},
            )


    def handle_video_tracks(self, parsed_url):
        """Return the number and types of video container tracks."""

        try:
            content_length = int(
                self.headers.get("Content-Length", 0)
            )

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized video."},
                )
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                input_file = Path(temp_dir) / "input.mp4"
                input_file.write_bytes(video_data)

                tracks = get_video_tracks(input_file)

            self.send_json(200, tracks)

        except (ValueError, subprocess.CalledProcessError):
            self.send_json(
                400,
                {"error": "FFprobe could not read the tracks."},
            )

        except subprocess.TimeoutExpired:
            self.send_json(
                504,
                {"error": "FFprobe timed out."},
            )

        except Exception:
            self.send_json(
                500,
                {"error": "Track extraction failed."},
            )


    def handle_video_gop(self, parsed_url):
        """Return GOP information as JSON."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))

            if content_length <= 0 or content_length > MAX_VIDEO_FILE_SIZE:
                self.send_json(400, {"error": "Invalid or oversized video."})
                return

            video_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                input_file = Path(temp_dir) / "input.mp4"
                input_file.write_bytes(video_data)
                gop = get_video_gop(input_file)

            self.send_json(200, gop)

        except (ValueError, subprocess.CalledProcessError):
            self.send_json(400, {"error": "FFprobe could not read video frames."})

        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "FFprobe timed out."})

        except Exception:
            self.send_json(500, {"error": "GOP extraction failed."})


    def handle_video_convert(self, parsed_url):
        query = parse_qs(parsed_url.query)
        ladder = parsed_url.path == "/video/ladder"
        codec = query.get("codec", [""])[0]
        try:
            bitrate = int(query.get("bitrate_kbps", ["1000"])[0])
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid bitrate or upload length."})
            return
        if length <= 0 or (not ladder and (codec not in VIDEO_CODECS or not 50 <= bitrate <= 20000)):
            self.send_json(400, {"error": "Invalid codec, bitrate or upload."})
            return
        if length > MAX_VIDEO_FILE_SIZE:
            self.send_json(413, {"error": "Video exceeds the upload limit."})
            return

        extension = "zip" if ladder else VIDEO_CODECS[codec][2]
        try:
            with tempfile.TemporaryDirectory() as directory:
                source = Path(directory) / "source"
                output = Path(directory) / f"converted.{extension}"
                source.write_bytes(self.rfile.read(length))
                if ladder:
                    output = package_hls(source, Path(directory))
                else:
                    transcode_video(source, output, codec, bitrate)
                data = output.read_bytes()
        except (ValueError, subprocess.CalledProcessError):
            self.send_json(400, {"error": "FFmpeg could not process the upload."})
            return
        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "Video conversion timed out."})
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/zip" if ladder else f"video/{extension}")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path in ("/video/convert", "/video/ladder"):
            self.handle_video_convert(parsed_url)
            return

        if parsed_url.path == "/video/resize":
            self.handle_video_resize(parsed_url)
            return

        if parsed_url.path == "/video/chroma":
            self.handle_video_chroma(parsed_url)
            return
        
        if parsed_url.path == "/video/info":
            self.handle_video_info(parsed_url)
            return
        
        if parsed_url.path == "/video/container":
            self.handle_video_container(parsed_url)
            return

        if parsed_url.path == "/video/tracks":
            self.handle_video_tracks(parsed_url)
            return

        if parsed_url.path == "/video/motion":
            self.handle_video_motion(parsed_url)
            return

        if parsed_url.path == "/video/histogram":
            self.handle_video_histogram(parsed_url)
            return

        if parsed_url.path == "/video/gop":
            self.handle_video_gop(parsed_url)
            return

        if parsed_url.path != "/battle":
            self.send_json(404, {"error": "Not found"})
            return
        
        try:
            parameters = parse_qs(parsed_url.query)

            target_values = parameters.get("target_size")

            if not target_values:
                self.send_json(
                    400,
                    {"error": "target_size is required"},
                )
                return

            target_size = int(target_values[0])

            if target_size <= 0:
                self.send_json(
                    400,
                    {"error": "target_size must be positive"},
                )
                return

            content_length = int(
                self.headers.get("Content-Length", 0)
            )

            if content_length <= 0 or content_length > MAX_FILE_SIZE:
                self.send_json(
                    400,
                    {"error": "Invalid or oversized image"},
                )
                return

            image_data = self.rfile.read(content_length)

            with tempfile.TemporaryDirectory() as temp_dir:
                folder = Path(temp_dir)

                input_file = folder / "input_image"
                original_file = folder / "original_gray.png"

                input_file.write_bytes(image_data)

                # Convert the input to grayscale, as in S1.
                run_ffmpeg([
                    "ffmpeg",
                    "-hide_banner",
                    "-loglevel", "error",
                    "-y",
                    "-i", str(input_file),
                    "-frames:v", "1",
                    "-vf", "format=gray",
                    str(original_file),
                ])

                if not original_file.is_file():
                    raise RuntimeError(
                        "Could not convert input image."
                    )

                jpeg = find_best_encoding(
                    original_file,
                    target_size,
                    "mjpeg",
                    folder,
                )

                jpeg2000 = find_best_encoding(
                    original_file,
                    target_size,
                    "jpeg2000",
                    folder,
                )

                response = {
                    "target_size_bytes": target_size,
                    "jpeg": jpeg,
                    "jpeg2000": jpeg2000,
                }

                self.send_json(200, response)

        except ValueError:
            self.send_json(
                400,
                {"error": "target_size must be an integer"},
            )

        except Exception as exc:
            self.send_json(
                500,
                {"error": str(exc)},
            )


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8001), FFmpegHandler)
    print("FFmpeg service running on port 8001")
    server.serve_forever()
