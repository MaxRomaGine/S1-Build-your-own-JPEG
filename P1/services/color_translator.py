import subprocess
import numpy as np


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
            "ffmpeg", "-loglevel", "error", "-y",
            "-i", str(input_image),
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
