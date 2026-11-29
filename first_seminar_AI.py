"""Seminar 1 - AI-reviewed version.

This file keeps the same exercises but separates algorithms from the demo.
The original first_seminar.py is intentionally left untouched.
"""

from pathlib import Path
import re
import shutil
import subprocess

import numpy as np
from PIL import Image
from scipy.fft import dctn, idctn


class ColorTranslator:
    def rgb_to_yuv(self, r, g, b):
        y = 0.299 * r + 0.587 * g + 0.114 * b
        u = 0.492 * (b - y)
        v = 0.877 * (r - y)
        return y, u, v

    def yuv_to_rgb(self, y, u, v):
        r = y + 1.140 * v
        g = y - 0.395 * u - 0.581 * v
        b = y + 2.032 * u
        return round(r), round(g), round(b)

    def resize_image(self, input_image, output_image, factor):
        self._resize(input_image, output_image, factor, "bicubic")

    def resize_image_lanczos(self, input_image, output_image, factor):
        self._resize(input_image, output_image, factor, "lanczos")

    def _resize(self, input_image, output_image, factor, algorithm):
        if factor <= 0:
            raise ValueError("Resize factor must be positive")

        command = [
            "ffmpeg", "-loglevel", "error", "-y", "-i", str(input_image),
            "-vf", f"scale=iw/{factor}:ih/{factor}:flags={algorithm}",
            str(output_image),
        ]
        subprocess.run(command, check=True)

    def zigzag(self, matrix):
        matrix = np.asarray(matrix)
        if matrix.shape != (8, 8):
            raise ValueError("Zigzag expects an 8x8 matrix")

        result = []
        for diagonal in range(15):
            cells = []
            for row in range(8):
                col = diagonal - row
                if 0 <= col < 8:
                    cells.append(matrix[row, col].item())
            if diagonal % 2 == 0:
                cells.reverse()
            result.extend(cells)
        return result

    def inverse_zigzag(self, values):
        if len(values) != 64:
            raise ValueError("Inverse zigzag expects 64 values")

        matrix = [[0] * 8 for _ in range(8)]
        index = 0
        for diagonal in range(15):
            positions = []
            for row in range(8):
                col = diagonal - row
                if 0 <= col < 8:
                    positions.append((row, col))
            if diagonal % 2 == 0:
                positions.reverse()
            for row, col in positions:
                matrix[row][col] = values[index]
                index += 1
        return matrix


class JPEGBlock:
    def __init__(self):
        self.luminance_table = np.array([
            [16, 11, 10, 16, 24, 40, 51, 61],
            [12, 12, 14, 19, 26, 58, 60, 55],
            [14, 13, 16, 24, 40, 57, 69, 56],
            [14, 17, 22, 29, 51, 87, 80, 62],
            [18, 22, 37, 56, 68, 109, 103, 77],
            [24, 35, 55, 64, 81, 104, 113, 92],
            [49, 64, 78, 87, 103, 121, 120, 101],
            [72, 92, 95, 98, 112, 100, 103, 99],
        ], dtype=float)

    def quantization_table(self, quality):
        if (isinstance(quality, (bool, np.bool_))
                or not isinstance(quality, (int, np.integer))
                or not 1 <= quality <= 100):
            raise ValueError("Quality must be an integer between 1 and 100")

        if quality < 50:
            scale = 5000 / quality
        else:
            scale = 200 - 2 * quality

        table = np.floor((self.luminance_table * scale + 50) / 100)
        return np.clip(table, 1, 255)

    def encode(self, block, quality):
        pixels = np.asarray(block, dtype=float)
        if pixels.shape != (8, 8):
            raise ValueError("DCT expects an 8x8 block")
        if not np.all(np.isfinite(pixels)) or np.any((pixels < 0) | (pixels > 255)):
            raise ValueError("Pixels must be between 0 and 255")

        dct_values = dctn(pixels - 128, type=2, norm="ortho")
        table = self.quantization_table(quality)
        return np.round(dct_values / table).astype(int)

    def decode(self, coefficients, quality):
        coefficients = np.asarray(coefficients, dtype=float)
        if coefficients.shape != (8, 8):
            raise ValueError("Inverse DCT expects an 8x8 block")

        table = self.quantization_table(quality)
        dct_values = coefficients * table
        pixels = idctn(dct_values, type=2, norm="ortho") + 128
        return np.clip(np.round(pixels), 0, 255).astype(np.uint8)


class RLE:
    def encode(self, values):
        values = list(values)
        if not values:
            return []

        result = []
        current = int(values[0])
        count = 1
        for value in values[1:]:
            value = int(value)
            if value == current:
                count += 1
            else:
                result.append((current, count))
                current = value
                count = 1
        result.append((current, count))
        return result

    def decode(self, encoded):
        result = []
        for value, count in encoded:
            if (isinstance(count, bool) or not isinstance(count, (int, np.integer))
                    or count <= 0):
                raise ValueError("RLE counts must be positive integers")
            result.extend([int(value)] * count)
        return result


class WaveletCodec:
    def encode(self, image):
        image = np.asarray(image, dtype=float)
        if image.ndim != 2 or any(size % 2 != 0 for size in image.shape):
            raise ValueError("DWT expects a 2D image with even dimensions")
        import pywt
        return pywt.dwt2(image, "haar")

    def decode(self, coefficients):
        import pywt
        return pywt.idwt2(coefficients, "haar")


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
    """Return the reconstructed grayscale image and number of RLE pairs.

    This is NOT a complete .jpg bitstream encoder; the pair count is not bytes.
    """
    pixels = np.asarray(image)
    if pixels.ndim != 2 or pixels.shape[0] % 8 or pixels.shape[1] % 8:
        raise ValueError("Image must be grayscale with dimensions divisible by 8")
    if not np.issubdtype(pixels.dtype, np.number):
        raise ValueError("Image must contain numeric pixels")
    if not np.all(np.isfinite(pixels)) or np.any((pixels < 0) | (pixels > 255)):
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
            result[row:row + 8, col:col + 8] = codec.decode(restored, quality)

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
        Image.fromarray(values.astype(np.uint8)).save(folder / f"{name}.png")

    restored = np.clip(np.round(wavelet.decode(coefficients)), 0, 255)
    Image.fromarray(restored.astype(np.uint8)).save(folder / "reconstructed.png")
    return restored.astype(np.uint8)


def ffmpeg_encode(source, destination, quality, codec=None):
    """Encode a single grayscale image with FFmpeg."""
    command = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(source),
               "-frames:v", "1"]
    if codec is not None:
        command.extend(["-c:v", codec])
    command.extend(["-q:v", str(quality), "-pix_fmt", "gray", str(destination)])
    subprocess.run(command, check=True)
    return Path(destination).stat().st_size


def ffmpeg_metrics(original_file, compressed_file):
    """Read PSNR and SSIM from FFmpeg; both inputs must be same dimensions."""
    measurements = {}
    for metric in ("psnr", "ssim"):
        command = [
            "ffmpeg", "-hide_banner", "-i", str(original_file),
            "-i", str(compressed_file), "-filter_complex", metric,
            "-f", "null", "-",
        ]
        output = subprocess.run(command, capture_output=True, text=True, check=True)
        pattern = r"average:([\d.]+|inf)" if metric == "psnr" else r"All:([\d.]+)"
        match = re.search(pattern, output.stderr)
        if match is None:
            raise RuntimeError(f"FFmpeg did not return {metric}")
        measurements[metric] = float(match.group(1))
    return measurements


def main():
    """Run the demonstrations only when this file is executed directly."""
    project = Path(__file__).resolve().parent
    source_image = project / "Images" / "Exercise3.jpeg"
    if not source_image.is_file():
        print("Image not found:", source_image)
        return

    folder8 = project / "Exercise8"
    folder9 = project / "Exercise9"
    folder8.mkdir(exist_ok=True)
    folder9.mkdir(exist_ok=True)

    gray = Image.open(source_image).convert("L").resize((192, 256))
    original_file = folder8 / "original_gray.png"
    gray.save(original_file)
    original = np.asarray(gray)

    print("\nExercise 8: Mini JPEG")
    for quality in (90, 50, 10):
        reconstructed, pairs = mini_jpeg_roundtrip(original, quality)
        Image.fromarray(reconstructed).save(folder8 / f"mini_q{quality}_AI.png")
        print(f"Quality {quality}: {pairs} RLE pairs, "
              f"PSNR {calculate_psnr(original, reconstructed):.2f} dB")

    print("\nExercise 9: Wavelets")
    wavelet_reconstructed = save_wavelet_bands(original, folder9)
    print("DWT reconstruction correct:", np.array_equal(original, wavelet_reconstructed))

    if shutil.which("ffmpeg") is None:
        print("FFmpeg not installed: skipping JPEG/JPEG2000 comparison")
        return

    print("\nExercise 9: JPEG vs JPEG2000")
    jpeg_file = folder8 / "ffmpeg_q31.jpg"
    jpeg_size = ffmpeg_encode(original_file, jpeg_file, 31)
    candidates = []
    for q in (50, 60, 70, 80, 90, 100):
        jp2_file = folder9 / f"jpeg2000_q{q}.jp2"
        size = ffmpeg_encode(original_file, jp2_file, q, codec="jpeg2000")
        candidates.append((abs(size - jpeg_size), size, jp2_file))

    _, jp2_size, chosen_jp2 = min(candidates)
    for filename, size in [(jpeg_file, jpeg_size), (chosen_jp2, jp2_size)]:
        metrics = ffmpeg_metrics(original_file, filename)
        print(f"{filename.name}: {size} bytes, "
              f"PSNR {metrics['psnr']:.2f} dB, SSIM {metrics['ssim']:.4f}")


if __name__ == "__main__":
    main()
