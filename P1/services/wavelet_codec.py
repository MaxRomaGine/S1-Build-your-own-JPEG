import numpy as np
import pywt


class WaveletCodec:
    def encode(self, image):
        image = np.asarray(image, dtype=float)

        if image.ndim != 2 or any(size % 2 != 0 for size in image.shape):
            raise ValueError("DWT expects a 2D image with even dimensions")

        return pywt.dwt2(image, "haar")

    def decode(self, coefficients):
        return pywt.idwt2(coefficients, "haar")
