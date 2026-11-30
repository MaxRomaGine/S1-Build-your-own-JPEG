import numpy as np
from pathlib import Path
import re
import subprocess

from services.color_translator import ColorTranslator
from services.jpeg_block import JPEGBlock
from services.rle import RLE
from PIL import Image
from services.wavelet_codec import WaveletCodec

def calculate_psnr(original, reconstructed):
    a = np.asarray(original, dtype=float)
    b = np.asarray(reconstructed, dtype=float)

    if a.shape != b.shape:
        raise ValueError("Images must have the same size")

    if a.size == 0:
        raise ValueError("Images cannot be empty")

    mse = np.mean((a - b) ** 2)

    if mse == 0:
        return float("inf")

    return float(10 * np.log10(255 ** 2 / mse))


def mini_jpeg_roundtrip(image, quality):
    """Reconstruct a grayscale image using the Mini-JPEG pipeline."""
    pixels = np.asarray(image)

    if (
        pixels.ndim != 2
        or pixels.shape[0] % 8
        or pixels.shape[1] % 8
    ):
        raise ValueError(
            "Image must be grayscale with dimensions divisible by 8"
        )

    if not np.issubdtype(pixels.dtype, np.number):
        raise ValueError("Image must contain numeric pixels")

    if (
        not np.all(np.isfinite(pixels))
        or np.any((pixels < 0) | (pixels > 255))
    ):
        raise ValueError("Pixels must be between 0 and 255")

    codec = JPEGBlock()
    translator = ColorTranslator()
    rle = RLE()

    result = np.zeros(pixels.shape, dtype=np.uint8)
    total_pairs = 0

    for row in range(0, pixels.shape[0], 8):
        for col in range(0, pixels.shape[1], 8):
            block = pixels[row:row + 8, col:col + 8]

            quantized = codec.encode(block, quality)
            zigzag_values = translator.zigzag(quantized)

            compressed = rle.encode(zigzag_values)
            total_pairs += len(compressed)

            decompressed = rle.decode(compressed)
            restored = translator.inverse_zigzag(decompressed)

            result[row:row + 8, col:col + 8] = codec.decode(
                restored, quality
            )

    return result, total_pairs

def save_wavelet_bands(image, folder):
    """Save LL/LH/HL/HH previews and a reconstructed grayscale PNG."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    wavelet = WaveletCodec()
    coefficients = wavelet.encode(image)
    ll, (lh, hl, hh) = coefficients

    for name, band in [("LL", ll), ("LH", lh), ("HL", hl), ("HH", hh)]:
        values = np.abs(band)

        if values.max() > 0:
            values = values / values.max() * 255

        Image.fromarray(values.astype(np.uint8)).save(
            folder / f"{name}.png"
        )

    restored = np.clip(np.round(wavelet.decode(coefficients)), 0, 255)

    Image.fromarray(restored.astype(np.uint8)).save(
        folder / "reconstructed.png"
    )

    return restored.astype(np.uint8)


def ffmpeg_encode(source, destination, quality, codec=None):
    """Encode a single grayscale image with FFmpeg."""
    command = [
        "ffmpeg",
        "-loglevel", "error",
        "-y",
        "-i", str(source),
        "-frames:v", "1",
    ]

    if codec is not None:
        command.extend(["-c:v", codec])

    command.extend([
        "-q:v", str(quality),
        "-pix_fmt", "gray",
        str(destination),
    ])

    subprocess.run(command, check=True)

    return Path(destination).stat().st_size


def ffmpeg_metrics(original_file, compressed_file):
    """Read PSNR and SSIM from FFmpeg; both inputs must be same dimensions."""
    measurements = {}

    for metric in ("psnr", "ssim"):
        command = [
            "ffmpeg",
            "-hide_banner",
            "-i", str(original_file),
            "-i", str(compressed_file),
            "-filter_complex", metric,
            "-f", "null", "-",
        ]

        output = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )

        pattern = (
            r"average:([\d.]+|inf)"
            if metric == "psnr"
            else r"All:([\d.]+)"
        )

        match = re.search(pattern, output.stderr)

        if match is None:
            raise RuntimeError(f"FFmpeg did not return {metric}")

        measurements[metric] = float(match.group(1))

    return measurements