from io import BytesIO
import pytest
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

import json
import urllib.error
from unittest.mock import patch
from app.main import app


client = TestClient(app)


def create_test_image(width=32, height=32, color=(255, 0, 0)):
    """Create a small test PNG image in memory."""
    image = Image.new("RGB", (width, height), color)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)

    return buffer


# ---------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------

def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------
# RGB to YUV
# ---------------------------------------------------------------------

def test_rgb_to_yuv():
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 255, "g": 0, "b": 0},
    )

    assert response.status_code == 200

    data = response.json()

    assert set(data.keys()) == {"y", "u", "v"}
    assert data["y"] == pytest.approx(76.245)
    assert data["u"] == pytest.approx(-37.51254)    
    assert data["v"] == pytest.approx(156.768135)

def test_rgb_to_yuv_rejects_invalid_values():
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 300, "g": 0, "b": 0},
    )

    assert response.status_code == 422


# ---------------------------------------------------------------------
# Image resize
# ---------------------------------------------------------------------

def test_image_resize():
    image_buffer = create_test_image(32, 32)

    response = client.post(
        "/image/resize",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"factor": 2},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"

    resized = Image.open(BytesIO(response.content))

    assert resized.size == (16, 16)


def test_image_resize_rejects_invalid_factor():
    image_buffer = create_test_image()

    response = client.post(
        "/image/resize",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"factor": 0},
    )

    assert response.status_code == 400


# ---------------------------------------------------------------------
# Chroma subsampling
# ---------------------------------------------------------------------

def test_image_chroma():
    image_buffer = create_test_image()

    response = client.post(
        "/image/chroma",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"subsampling": "4:2:0"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"

    result_image = Image.open(BytesIO(response.content))

    assert result_image.format == "JPEG"
    assert result_image.size == (32, 32)


def test_image_chroma_rejects_invalid_mode():
    image_buffer = create_test_image()

    response = client.post(
        "/image/chroma",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"subsampling": "invalid"},
    )

    assert response.status_code == 400


# ---------------------------------------------------------------------
# Mini-JPEG
# ---------------------------------------------------------------------

def test_jpeg_encode():
    image_buffer = create_test_image(32, 32)

    response = client.post(
        "/jpeg/encode",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"quality": 50},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["quality"] == 50
    assert data["width"] == 32
    assert data["height"] == 32
    assert data["rle_pairs"] > 0
    assert data["psnr"] is None or data["psnr"] > 0

def test_jpeg_encode_rejects_invalid_quality():
    image_buffer = create_test_image(32, 32)

    response = client.post(
        "/jpeg/encode",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"quality": 101},
    )

    assert response.status_code == 400


def test_jpeg_encode_rejects_small_image():
    image_buffer = create_test_image(4, 4)

    response = client.post(
        "/jpeg/encode",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
    )

    assert response.status_code == 400


# ---------------------------------------------------------------------
# JPEG vs JPEG2000 battle
# ---------------------------------------------------------------------

def test_battle_success(monkeypatch):
    """Test a successful JPEG vs JPEG2000 comparison."""

    expected_result = {
        "jpeg": {"psnr": 35.5, "ssim": 0.95},
        "jpeg2000": {"psnr": 38.2, "ssim": 0.97},
    }

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith("/battle?target_size=10000")
        assert request.method == "POST"
        assert timeout == 120

        return BytesIO(json.dumps(expected_result).encode("utf-8"))

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    image_buffer = create_test_image(32, 32)

    response = client.post(
        "/battle",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"target_size": 10000},
    )

    assert response.status_code == 200
    assert response.json() == expected_result


def test_battle_rejects_invalid_image():
    """Test that an invalid image is rejected."""

    response = client.post(
        "/battle",
        files={
            "file": ("invalid.png", b"not an image", "image/png"),
        },
        params={"target_size": 10000},
    )

    assert response.status_code == 400


def test_battle_rejects_invalid_target_size():
    """Test that a non-positive target size is rejected."""

    image_buffer = create_test_image()

    response = client.post(
        "/battle",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"target_size": 0},
    )

    assert response.status_code == 422


def test_battle_handles_ffmpeg_http_error(monkeypatch):
    """Test that FFmpeg HTTP errors are converted to HTTP 502."""

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            url=request.full_url,
            code=500,
            msg="Internal Server Error",
            hdrs=None,
            fp=BytesIO(b"FFmpeg processing failed"),
        )

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    image_buffer = create_test_image()

    response = client.post(
        "/battle",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"target_size": 10000},
    )

    assert response.status_code == 502
    assert "FFmpeg service error" in response.json()["detail"]


def test_battle_handles_connection_error(monkeypatch):
    """Test that FFmpeg connection failures are handled."""

    def mock_urlopen(request, timeout):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    image_buffer = create_test_image()

    response = client.post(
        "/battle",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"target_size": 10000},
    )

    assert response.status_code == 502
    assert "Could not communicate" in response.json()["detail"]


def test_battle_handles_invalid_ffmpeg_json(monkeypatch):
    """Test that malformed FFmpeg JSON responses are rejected."""

    def mock_urlopen(request, timeout):
        return BytesIO(b"this is not valid JSON")

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    image_buffer = create_test_image()

    response = client.post(
        "/battle",
        files={
            "file": ("test.png", image_buffer, "image/png"),
        },
        params={"target_size": 10000},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "FFmpeg returned an invalid JSON response."
    )


# ---------------------------------------------------------------------
# Video resizing
# ---------------------------------------------------------------------

def test_video_resize_success(monkeypatch):
    """Test a successful video resize request."""

    expected_video = b"resized mp4 content"

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith(
            "/video/resize?width=640&height=360"
        )
        assert request.method == "POST"
        assert request.data == b"original mp4 content"
        assert timeout == 300

        return BytesIO(expected_video)

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    response = client.post(
        "/video/resize",
        files={
            "file": (
                "video.mp4",
                b"original mp4 content",
                "video/mp4",
            ),
        },
        params={"width": 640, "height": 360},
    )

    assert response.status_code == 200
    assert response.content == expected_video
    assert response.headers["content-type"] == "video/mp4"
    assert "resized_video.mp4" in response.headers["content-disposition"]


def test_video_resize_rejects_odd_dimensions():
    response = client.post(
        "/video/resize",
        files={
            "file": ("video.mp4", b"video content", "video/mp4"),
        },
        params={"width": 641, "height": 360},
    )

    assert response.status_code == 400


def test_video_resize_rejects_empty_file():
    response = client.post(
        "/video/resize",
        files={
            "file": ("video.mp4", b"", "video/mp4"),
        },
        params={"width": 640, "height": 360},
    )

    assert response.status_code == 400


def test_video_resize_rejects_oversized_file():
    from app.main import MAX_VIDEO_UPLOAD_BYTES

    response = client.post(
        "/video/resize",
        files={
            "file": (
                "video.mp4",
                b"x" * (MAX_VIDEO_UPLOAD_BYTES + 1),
                "video/mp4",
            ),
        },
        params={"width": 640, "height": 360},
    )

    assert response.status_code == 413


def test_video_resize_rejects_invalid_dimensions():
    response = client.post(
        "/video/resize",
        files={
            "file": ("video.mp4", b"video content", "video/mp4"),
        },
        params={"width": 0, "height": 360},
    )

    assert response.status_code == 422


# ---------------------------------------------------------------------
# Video chroma subsampling
# ---------------------------------------------------------------------

def test_video_chroma_success(monkeypatch):
    """Test successful chroma subsampling conversion."""

    expected_video = b"converted mp4 content"

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith(
            "/video/chroma?subsampling=444"
        )
        assert request.method == "POST"
        assert request.data == b"original mp4 content"
        assert timeout == 300

        return BytesIO(expected_video)

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    response = client.post(
        "/video/chroma",
        files={
            "file": (
                "video.mp4",
                b"original mp4 content",
                "video/mp4",
            ),
        },
        params={"subsampling": "444"},
    )

    assert response.status_code == 200
    assert response.content == expected_video
    assert response.headers["content-type"] == "video/mp4"
    assert "video_444.mp4" in response.headers["content-disposition"]


def test_video_chroma_supports_all_formats(monkeypatch):
    """Test that all three chroma formats are accepted."""

    def mock_urlopen(request, timeout):
        return BytesIO(b"converted video")

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    for subsampling in ("444", "422", "420"):
        response = client.post(
            "/video/chroma",
            files={
                "file": ("video.mp4", b"video content", "video/mp4"),
            },
            params={"subsampling": subsampling},
        )

        assert response.status_code == 200


def test_video_chroma_rejects_invalid_format():
    response = client.post(
        "/video/chroma",
        files={
            "file": ("video.mp4", b"video content", "video/mp4"),
        },
        params={"subsampling": "411"},
    )

    assert response.status_code == 422


def test_video_chroma_rejects_empty_file():
    response = client.post(
        "/video/chroma",
        files={
            "file": ("video.mp4", b"", "video/mp4"),
        },
        params={"subsampling": "420"},
    )

    assert response.status_code == 400


def test_video_chroma_rejects_oversized_file():
    from app.main import MAX_VIDEO_UPLOAD_BYTES

    response = client.post(
        "/video/chroma",
        files={
            "file": (
                "video.mp4",
                b"x" * (MAX_VIDEO_UPLOAD_BYTES + 1),
                "video/mp4",
            ),
        },
        params={"subsampling": "420"},
    )

    assert response.status_code == 413


def test_video_info_success(monkeypatch):
    """Test successful video metadata extraction."""

    expected_metadata = {
        "codec": "h264",
        "profile": "High",
        "width": 320,
        "height": 180,
        "bitrate": 500000,
        "frame_rate": 24.0,
        "pixel_format": "yuv420p",
        "duration": 596.46,
    }

    def mock_urlopen(request, timeout):
        assert request.full_url == "http://ffmpeg:8001/video/info"
        assert request.method == "POST"
        assert request.data == b"fake video data"
        assert timeout == 300

        return BytesIO(json.dumps(expected_metadata).encode("utf-8"))

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/info",
        files={"file": ("video.mp4", b"fake video data", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.json() == expected_metadata


def test_video_info_rejects_empty_file():
    response = client.post(
        "/video/info",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded video is empty."


def test_video_info_rejects_oversized_file():
    from app.main import MAX_VIDEO_UPLOAD_BYTES

    response = client.post(
        "/video/info",
        files={
            "file": (
                "large.mp4",
                b"x" * (MAX_VIDEO_UPLOAD_BYTES + 1),
                "video/mp4",
            )
        },
    )

    assert response.status_code == 413


def test_video_info_handles_ffmpeg_error(monkeypatch):
    import urllib.error

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error": "FFprobe could not process the video."}'),
        )

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/info",
        files={"file": ("video.mp4", b"fake video data", "video/mp4")},
    )

    assert response.status_code == 502
    assert "FFmpeg service error" in response.json()["detail"]

# ---------------------------------------------------------------------
# Video container
# ---------------------------------------------------------------------

def test_video_container_success(monkeypatch):
    """Test successful creation of a video with three audio tracks."""

    expected_video = b"video with three audio tracks"

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith("/video/container")
        assert request.method == "POST"
        assert request.data == b"original mp4 content"
        assert timeout == 300

        return BytesIO(expected_video)

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    response = client.post(
        "/video/container",
        files={
            "file": ("video.mp4", b"original mp4 content", "video/mp4"),
        },
    )

    assert response.status_code == 200
    assert response.content == expected_video
    assert response.headers["content-type"] == "video/mp4"
    assert "bbb_20s.mp4" in response.headers["content-disposition"]


def test_video_container_rejects_empty_file():
    response = client.post(
        "/video/container",
        files={
            "file": ("video.mp4", b"", "video/mp4"),
        },
    )

    assert response.status_code == 400


def test_video_container_rejects_oversized_file():
    from app.main import MAX_VIDEO_UPLOAD_BYTES

    response = client.post(
        "/video/container",
        files={
            "file": (
                "video.mp4",
                b"x" * (MAX_VIDEO_UPLOAD_BYTES + 1),
                "video/mp4",
            ),
        },
    )

    assert response.status_code == 413


def test_video_container_handles_ffmpeg_error(monkeypatch):
    import urllib.error

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            500,
            "FFmpeg error",
            {},
            None,
        )

    monkeypatch.setattr(
        "app.main.urllib.request.urlopen",
        mock_urlopen,
    )

    response = client.post(
        "/video/container",
        files={
            "file": ("video.mp4", b"video content", "video/mp4"),
        },
    )

    assert response.status_code == 502
    assert "FFmpeg service error" in response.json()["detail"]

# ---------------------------------------------------------------------
# S2 Exercise 6 - Video track counter
# ---------------------------------------------------------------------

def test_video_tracks_success(monkeypatch):
    expected = {
        "track_count": 4,
        "tracks": [
            {"index": 0, "codec_type": "video", "codec_name": "h264"},
            {"index": 1, "codec_type": "audio", "codec_name": "aac"},
            {"index": 2, "codec_type": "audio", "codec_name": "mp3"},
            {"index": 3, "codec_type": "audio", "codec_name": "ac3"},
        ],
    }

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith("/video/tracks")
        assert request.method == "POST"
        assert request.data == b"video content"

        return BytesIO(json.dumps(expected).encode("utf-8"))

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/tracks",
        files={"file": ("video.mp4", b"video content", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_video_tracks_rejects_empty_file():
    response = client.post(
        "/video/tracks",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_video_tracks_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr("app.main.MAX_VIDEO_UPLOAD_BYTES", 10)

    response = client.post(
        "/video/tracks",
        files={"file": ("large.mp4", b"x" * 11, "video/mp4")},
    )

    assert response.status_code == 413


def test_video_tracks_handles_ffmpeg_error(monkeypatch):

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error": "Invalid video"}'),
        )

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/tracks",
        files={"file": ("video.mp4", b"invalid video", "video/mp4")},
    )

    assert response.status_code == 502

# ---------------------------------------------------------------------
# S2 Exercise 7 - Macroblocks and motion vectors
# ---------------------------------------------------------------------

def test_video_motion_success(monkeypatch):
    expected = b"video with motion overlays"

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith("/video/motion")
        assert request.method == "POST"
        assert request.data == b"video content"

        assert timeout == 300
        return BytesIO(expected)

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/motion",
        files={"file": ("video.mp4", b"video content", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.content == expected
    assert response.headers["content-type"] == "video/mp4"
    assert "bbb_motion.mp4" in response.headers["content-disposition"]


def test_video_motion_rejects_empty_file():
    response = client.post(
        "/video/motion",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_video_motion_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr("app.main.MAX_VIDEO_UPLOAD_BYTES", 10)

    response = client.post(
        "/video/motion",
        files={"file": ("large.mp4", b"x" * 11, "video/mp4")},
    )

    assert response.status_code == 413


def test_video_motion_handles_ffmpeg_error(monkeypatch):

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error": "Invalid video"}'),
        )

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/motion",
        files={"file": ("video.mp4", b"invalid video", "video/mp4")},
    )

    assert response.status_code == 502

# ---------------------------------------------------------------------
# S2 Exercise 8 - YUV histogram
# ---------------------------------------------------------------------

def test_video_histogram_success(monkeypatch):
    expected = b"video with YUV histograms"

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith("/video/histogram")
        assert request.method == "POST"
        assert request.data == b"video content"

        assert timeout == 300
        return BytesIO(expected)

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/histogram",
        files={"file": ("video.mp4", b"video content", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.content == expected
    assert response.headers["content-type"] == "video/mp4"
    assert "bbb_histogram.mp4" in response.headers["content-disposition"]


def test_video_histogram_rejects_empty_file():
    response = client.post(
        "/video/histogram",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_video_histogram_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr("app.main.MAX_VIDEO_UPLOAD_BYTES", 10)

    response = client.post(
        "/video/histogram",
        files={"file": ("large.mp4", b"x" * 11, "video/mp4")},
    )

    assert response.status_code == 413


def test_video_histogram_handles_ffmpeg_error(monkeypatch):

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error": "Invalid video"}'),
        )

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/histogram",
        files={"file": ("video.mp4", b"invalid video", "video/mp4")},
    )

    assert response.status_code == 502

# ---------------------------------------------------------------------
# S2 Exercise 9 - GOP explorer
# ---------------------------------------------------------------------

def test_video_gop_success(monkeypatch):
    expected = {
        "frame_count": 3,
        "frame_counts": {"I": 1, "P": 1, "B": 1},
        "file_size_bytes": 1000,
        "frames": [
            {"index": 0, "type": "I", "size_bytes": 500},
            {"index": 1, "type": "B", "size_bytes": 100},
            {"index": 2, "type": "P", "size_bytes": 200},
        ],
    }

    def mock_urlopen(request, timeout):
        assert request.full_url.endswith("/video/gop")
        assert request.method == "POST"
        assert request.data == b"video content"

        return BytesIO(json.dumps(expected).encode("utf-8"))

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/gop",
        files={"file": ("video.mp4", b"video content", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_video_gop_rejects_empty_file():
    response = client.post(
        "/video/gop",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )

    assert response.status_code == 400


def test_video_gop_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr("app.main.MAX_VIDEO_UPLOAD_BYTES", 10)

    response = client.post(
        "/video/gop",
        files={"file": ("large.mp4", b"x" * 11, "video/mp4")},
    )

    assert response.status_code == 413


def test_video_gop_handles_ffmpeg_error(monkeypatch):

    def mock_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            {},
            BytesIO(b'{"error": "Invalid video"}'),
        )

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)

    response = client.post(
        "/video/gop",
        files={"file": ("video.mp4", b"invalid video", "video/mp4")},
    )

    assert response.status_code == 502

