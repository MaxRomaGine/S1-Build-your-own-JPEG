import subprocess

import numpy as np
import pytest
from PIL import Image

from services.color_translator import ColorTranslator
from services.jpeg_block import JPEGBlock
from services.rle import RLE
from services.wavelet_codec import WaveletCodec

from services.jpeg_service import (
    calculate_psnr,
    ffmpeg_encode,
    ffmpeg_metrics,
    mini_jpeg_roundtrip,
    save_wavelet_bands,
)


def test_rgb_to_yuv_black_and_white():
    translator = ColorTranslator()
    assert translator.rgb_to_yuv(0, 0, 0) == (0, 0, 0)

    y, u, v = translator.rgb_to_yuv(255, 255, 255)

    assert y == pytest.approx(255)
    assert u == pytest.approx(0, abs=1e-10)
    assert v == pytest.approx(0, abs=1e-10)


def test_yuv_to_rgb_roundtrip():
    translator = ColorTranslator()
    original = (100, 150, 200)

    yuv = translator.rgb_to_yuv(*original)

    assert translator.yuv_to_rgb(*yuv) == original


def test_resize_image_calls_ffmpeg(monkeypatch):
    commands = []

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: commands.append((cmd, kw)),
    )

    ColorTranslator().resize_image("in.png", "out.png", 2)

    assert "scale=iw/2:ih/2:flags=bicubic" in commands[0][0]
    assert commands[0][1]["check"] is True


def test_resize_lanczos_calls_ffmpeg(monkeypatch):
    commands = []

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, **kw: commands.append(cmd),
    )

    ColorTranslator().resize_image_lanczos("in.png", "out.png", 4)

    assert "scale=iw/4:ih/4:flags=lanczos" in commands[0]


def test_resize_rejects_bad_factor():
    with pytest.raises(ValueError):
        ColorTranslator().resize_image("in.png", "out.png", 0)


def test_zigzag_expected_start_and_length():
    matrix = np.arange(64).reshape(8, 8)

    values = ColorTranslator().zigzag(matrix)

    assert values[:8] == [0, 1, 8, 16, 9, 2, 3, 10]
    assert len(values) == 64


def test_inverse_zigzag_recovers_matrix():
    translator = ColorTranslator()
    matrix = np.arange(64).reshape(8, 8)

    assert translator.inverse_zigzag(
        translator.zigzag(matrix)
    ) == matrix.tolist()


def test_zigzag_rejects_wrong_size():
    with pytest.raises(ValueError):
        ColorTranslator().zigzag([[1, 2], [3, 4]])

    with pytest.raises(ValueError):
        ColorTranslator().inverse_zigzag([0] * 63)


def test_jpeg_luminance_table():
    codec = JPEGBlock()

    assert codec.luminance_table.shape == (8, 8)
    assert codec.luminance_table[0, 0] == 16
    assert codec.luminance_table[7, 7] == 99


def test_quantization_table_qualities():
    codec = JPEGBlock()

    np.testing.assert_array_equal(
        codec.quantization_table(50),
        codec.luminance_table,
    )

    assert np.all(codec.quantization_table(100) == 1)
    assert np.all(codec.quantization_table(1) >= 1)


@pytest.mark.parametrize("quality", [0, 101, 2.5, True])
def test_quantization_rejects_invalid_quality(quality):
    with pytest.raises(ValueError):
        JPEGBlock().quantization_table(quality)


def test_jpeg_encode_and_decode_constant_block():
    codec = JPEGBlock()
    block = np.full((8, 8), 128, dtype=np.uint8)

    encoded = codec.encode(block, 90)
    decoded = codec.decode(encoded, 90)

    np.testing.assert_array_equal(
        encoded,
        np.zeros((8, 8), dtype=int),
    )

    np.testing.assert_array_equal(decoded, block)


def test_jpeg_encode_and_decode_sample_block():
    codec = JPEGBlock()
    block = np.arange(64).reshape(8, 8) + 60

    encoded = codec.encode(block, 90)
    decoded = codec.decode(encoded, 90)

    assert encoded.shape == (8, 8)
    assert decoded.dtype == np.uint8
    assert np.mean(np.abs(decoded.astype(float) - block)) < 5


def test_jpeg_rejects_wrong_shape():
    codec = JPEGBlock()

    with pytest.raises(ValueError):
        codec.encode(np.zeros((4, 4)), 50)

    with pytest.raises(ValueError):
        codec.decode(np.zeros((4, 4)), 50)


def test_jpeg_rejects_invalid_pixels():
    with pytest.raises(ValueError):
        JPEGBlock().encode(np.full((8, 8), 300), 50)


def test_rle_encode_decode():
    rle = RLE()
    data = [0, 0, 0, 5, 5, 0, 0, 0]

    encoded = rle.encode(data)

    assert encoded == [(0, 3), (5, 2), (0, 3)]
    assert rle.decode(encoded) == data


def test_rle_empty_and_single_element():
    rle = RLE()

    assert rle.encode([]) == []
    assert rle.decode([]) == []
    assert rle.decode(rle.encode([9])) == [9]


def test_rle_rejects_bad_count():
    with pytest.raises(ValueError):
        RLE().decode([(0, 0)])


def test_wavelet_encodes_four_bands_and_decodes():
    pytest.importorskip("pywt")

    image = np.arange(256).reshape(16, 16)
    wavelet = WaveletCodec()

    ll, (lh, hl, hh) = wavelet.encode(image)

    assert all(
        band.shape == (8, 8)
        for band in [ll, lh, hl, hh]
    )

    np.testing.assert_allclose(
        wavelet.decode((ll, (lh, hl, hh))),
        image,
        atol=1e-10,
    )


def test_wavelet_rejects_odd_dimensions():
    with pytest.raises(ValueError):
        WaveletCodec().encode(np.zeros((7, 8)))


def test_psnr_identical_images():
    image = np.full((8, 8), 120)

    assert calculate_psnr(image, image) == float("inf")


def test_psnr_decreases_with_error():
    image = np.zeros((8, 8))

    assert calculate_psnr(image, image + 1) > calculate_psnr(
        image, image + 10
    )


def test_psnr_rejects_different_sizes():
    with pytest.raises(ValueError):
        calculate_psnr(
            np.zeros((8, 8)),
            np.zeros((16, 16)),
        )


def test_mini_jpeg_roundtrip_on_small_image():
    image = np.arange(256, dtype=np.uint8).reshape(16, 16)

    rebuilt, pairs = mini_jpeg_roundtrip(image, 90)

    assert rebuilt.shape == image.shape
    assert rebuilt.dtype == np.uint8
    assert pairs > 0
    assert calculate_psnr(image, rebuilt) > 25


def test_mini_jpeg_quality_comparison():
    image = np.arange(256, dtype=np.uint8).reshape(16, 16)

    high, _ = mini_jpeg_roundtrip(image, 90)
    low, _ = mini_jpeg_roundtrip(image, 10)

    assert calculate_psnr(image, high) >= calculate_psnr(
        image, low
    )


def test_mini_jpeg_rejects_wrong_dimensions():
    with pytest.raises(ValueError):
        mini_jpeg_roundtrip(
            np.zeros((10, 10), dtype=np.uint8),
            50,
        )


def test_save_wavelet_bands_creates_images(tmp_path):
    pytest.importorskip("pywt")

    original = np.arange(256, dtype=np.uint8).reshape(16, 16)

    rebuilt = save_wavelet_bands(original, tmp_path)

    for name in ("LL", "LH", "HL", "HH", "reconstructed"):
        assert (tmp_path / f"{name}.png").is_file()

    np.testing.assert_array_equal(rebuilt, original)

    assert Image.open(tmp_path / "LL.png").size == (8, 8)


def test_ffmpeg_encode_builds_command(tmp_path, monkeypatch):
    commands = []
    destination = tmp_path / "output.jp2"

    def fake_run(command, **kwargs):
        commands.append((command, kwargs))
        destination.write_bytes(b"abc")

    monkeypatch.setattr(subprocess, "run", fake_run)

    size = ffmpeg_encode(
        "in.png",
        destination,
        100,
        codec="jpeg2000",
    )

    assert size == 3
    assert "jpeg2000" in commands[0][0]
    assert commands[0][1]["check"] is True


def test_ffmpeg_metrics_parses_output(monkeypatch):
    def fake_run(command, **kwargs):
        if "psnr" in command:
            stderr = (
                "[Parsed_psnr_0] "
                "PSNR y:31.9 average:31.971461 min:31.9"
            )
        else:
            stderr = (
                "[Parsed_ssim_0] "
                "SSIM Y:0.838283 All:0.838283 (7.9)"
            )

        return subprocess.CompletedProcess(
            command,
            0,
            stderr=stderr,
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    metrics = ffmpeg_metrics("original.png", "output.jp2")

    assert metrics["psnr"] == pytest.approx(31.971461)
    assert metrics["ssim"] == pytest.approx(0.838283)


def test_imports_do_not_run_external_commands(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("Import must not launch external commands")

    monkeypatch.setattr(subprocess, "run", fail)

    import services.color_translator
    import services.jpeg_block
    import services.rle
    import services.wavelet_codec
    import services.jpeg_service