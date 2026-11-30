from io import BytesIO
import pytest
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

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