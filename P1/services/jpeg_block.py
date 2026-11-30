import numpy as np
from scipy.fft import dctn, idctn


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
        if (
            isinstance(quality, (bool, np.bool_))
            or not isinstance(quality, (int, np.integer))
            or not 1 <= quality <= 100
        ):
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

        if (
            not np.all(np.isfinite(pixels))
            or np.any((pixels < 0) | (pixels > 255))
        ):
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
