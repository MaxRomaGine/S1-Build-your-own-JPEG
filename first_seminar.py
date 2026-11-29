import subprocess
import numpy as np
from scipy.fft import dctn, idctn

#ex 8 imports:
import os
from PIL import Image

#ex 9 import
import pywt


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
        subprocess.run(["ffmpeg", "-y", "-i", input_image, "-vf", f"scale=iw/{factor}:ih/{factor}", output_image], check=True)

    def resize_image_lanczos(self, input_image, output_image, factor):
        subprocess.run(["ffmpeg", "-y", "-i", input_image, "-vf", f"scale=iw/{factor}:ih/{factor}", "-sws_flags", "lanczos", output_image], check=True)

    def zigzag(self, matrix):

        result = []
        for diagonal in range(15):
            cells = []
            for row in range(8):
                col = diagonal - row
                if 0 <= col < 8:
                    cells.append(matrix[row][col])
            if diagonal % 2 == 0:
                cells.reverse()
            result.extend(cells)
        return result

    def inverse_zigzag(self, values):
        matrix = [[0] * 8 for _ in range(8)]
        index = 0
        for diagonal in range(15):
            cells = []
            for row in range(8):
                col = diagonal - row
                if 0 <= col < 8:
                    cells.append((row, col))
            if diagonal % 2 == 0:
                cells.reverse()
            for row, col in cells:
                matrix[row][col] = values[index]
                index += 1
        return matrix

# Exercise 6: DCT and Quantization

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
            [72, 92, 95, 98, 112, 100, 103, 99]
        ])

    def quantization_table(self, quality):
        if quality < 1 or quality > 100:
            raise ValueError("Quality must be between 1 and 100")

        if quality < 50:
            scale = 5000 / quality
        else:
            scale = 200 - 2 * quality

        table = np.floor((self.luminance_table * scale + 50) / 100)
        table = np.clip(table, 1, 255)

        return table

    def encode(self, block, quality):
        pixels = np.array(block, dtype=float)
        
        pixels = pixels - 128

        dct_values = dctn(pixels, type=2, norm="ortho")

        table = self.quantization_table(quality)
        result = np.round(dct_values / table).astype(int)

        return result

    def decode(self, coefficients, quality):
        table = self.quantization_table(quality)

        dct_values = coefficients * table

        pixels = idctn(dct_values, type=2, norm="ortho")
        pixels = pixels + 128

        pixels = np.clip(np.round(pixels), 0, 255)

        return pixels.astype(int)


# Exercise 7: Run-Length Encoding

class RLE:

    def encode(self, values):
        result = []

        if len(values) == 0:
            return result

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
            for i in range(count):
                result.append(value)

        return result

# Exercise 8: Mini JPEG vs FFmpeg

os.makedirs("Exercise8", exist_ok=True)

original_image = Image.open("Images/Exercise3.jpeg").convert("L")
original_image = original_image.resize((192, 256))
original_image.save("Exercise8/original_gray.png")

original = np.array(original_image)

codec = JPEGBlock()
rle = RLE()

translator = ColorTranslator()

for quality in [90, 50, 10]:

    reconstructed = np.zeros_like(original)
    total_pairs = 0

    for row in range(0, original.shape[0], 8):
        for col in range(0, original.shape[1], 8):

            block = original[row:row+8, col:col+8]

            dct_block = codec.encode(block, quality)

            zigzag_values = translator.zigzag(dct_block)

            compressed = rle.encode(zigzag_values)
            total_pairs += len(compressed)

            decompressed = rle.decode(compressed)
            restored = translator.inverse_zigzag(decompressed)
            decoded_block = codec.decode(np.array(restored), quality)

            reconstructed[row:row+8, col:col+8] = decoded_block

    Image.fromarray(reconstructed).save(f"Exercise8/mini_q{quality}.png")

    mse = np.mean((original.astype(float) - reconstructed.astype(float)) ** 2)

    if mse == 0:
        psnr = float("inf")
    else:
        psnr = 10 * np.log10(255 ** 2 / mse)

    print("\nMini-JPEG quality:", quality)
    print("Total RLE pairs:", total_pairs)
    print("PSNR:", round(psnr, 2), "dB")


# Exercise 9: DWT

class WaveletCodec:

    def encode(self, image):
        coefficients = pywt.dwt2(image, "haar")
        return coefficients

    def decode(self, coefficients):
        image = pywt.idwt2(coefficients, "haar")
        return image

# Exercise 9: JPEG vs JPEG2000

subprocess.run([
    "ffmpeg", "-loglevel", "error", "-y",
    "-i", "Exercise8/original_gray.png",
    "-frames:v", "1",
    "-c:v", "jpeg2000",
    "-q:v", "50",
    "-pix_fmt", "gray",
    "Exercise9/jpeg2000_q50.jp2"
], check=True)

jpeg_size = os.path.getsize("Exercise8/ffmpeg_q31.jpg")
jp2_size = os.path.getsize("Exercise9/jpeg2000_q50.jp2")

print("\nJPEG vs JPEG2000:")
print("JPEG size:", jpeg_size, "bytes")
print("JPEG2000 size:", jp2_size, "bytes")


######################################  
############## TESTS #################
######################################



# Test exercise 2:

translator = ColorTranslator()

original_rgb = (100, 150, 200)

yuv = translator.rgb_to_yuv(*original_rgb)
reconstructed_rgb = translator.yuv_to_rgb(*yuv)

print("Original RGB:", original_rgb)
print("YUV:", yuv)
print("Reconstructed RGB:", reconstructed_rgb)
print("Did we do it correctly? ", original_rgb == reconstructed_rgb)

# Exercise 4 resizing:
#translator.resize_image("Images/Exercise3.jpeg", "Exercise4/half.png", 2)
#translator.resize_image("Images/Exercise3.jpeg", "Exercise4/quarter.png", 4)
#translator.resize_image("Images/Exercise3.jpeg", "Exercise4/eighth.png", 8)

# Exercise 4: Resizing using Lanczos
#translator.resize_image_lanczos("Images/Exercise3.jpeg", "Exercise4/half_lanczos.png", 2)

# Exercise 5 Zigzag testing:

matrix = []

for i in range(8):
    row = []
    for j in range(8):
        row.append(i * 8 + j)
    matrix.append(row)

zigzag_values = translator.zigzag(matrix)
reconstructed_matrix = translator.inverse_zigzag(zigzag_values)

print("\nZigzag list:")
print(zigzag_values)

print("\nDid we reconstruct correctly?", matrix == reconstructed_matrix)


# Test exercise 6:

block = []

for row in range(8):
    values = []
    for col in range(8):
        if (row + col) % 2 == 0:
            pixel = 50 + row * 12 + col * 7 + 24
        else:
            pixel = 50 + row * 12 + col * 7 - 24

        values.append(pixel)
    block.append(values)

codec = JPEGBlock()

for quality in [90, 50, 10]:
    encoded = codec.encode(block, quality)
    decoded = codec.decode(encoded, quality)

    print("\nQuality:", quality)
    print("Quantized DCT coefficients:\n", encoded)

    print("Zeros in high-frequency corner:",
          np.sum(encoded[4:, 4:] == 0), "/ 16")

    print("Mean absolute error:",
          np.mean(np.abs(np.array(block) - decoded)))

# Exercise 7 testing:

rle = RLE()

values = [0, 0, 0, 5, 5, 0, 0, 0]

compressed = rle.encode(values)
decompressed = rle.decode(compressed)

print("\nOriginal list:", values)
print("RLE encoded:", compressed)
print("RLE decoded:", decompressed)
print("Did we reconstruct correctly?", values == decompressed)


encoded_block = codec.encode(block, 50)

zigzag_list = translator.zigzag(encoded_block)

rle_data = rle.encode(zigzag_list)
recovered_list = rle.decode(rle_data)

print("\nExercise 7 with JPEG coefficients:")
print("Original values:", len(zigzag_list))
print("RLE pairs:", len(rle_data))
print("Did we reconstruct correctly?",
      zigzag_list == recovered_list)

# Exercise 8: FFmpeg comparison

for q in [2, 10, 31]:

    filename = f"Exercise8/ffmpeg_q{q}.jpg"

    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y",
        "-i", "Exercise8/original_gray.png",
        "-frames:v", "1",
        "-q:v", str(q),
        "-pix_fmt", "gray",
        filename
    ], check=True)

    compressed_image = np.array(Image.open(filename).convert("L"))

    mse = np.mean((original.astype(float) - compressed_image.astype(float)) ** 2)

    if mse == 0:
        psnr = float("inf")
    else:
        psnr = 10 * np.log10(255 ** 2 / mse)

    print("\nFFmpeg -q:v", q)
    print("File size:", os.path.getsize(filename), "bytes")
    print("PSNR:", round(psnr, 2), "dB")


# Exercise 9 testing:

os.makedirs("Exercise9", exist_ok=True)

wavelet = WaveletCodec()

coefficients = wavelet.encode(original)

LL, (LH, HL, HH) = coefficients

bands = [("LL", LL), ("LH", LH), ("HL", HL), ("HH", HH)]

for name, band in bands:
    values = np.abs(band)

    if np.max(values) > 0:
        values = values / np.max(values) * 255

    image = Image.fromarray(values.astype(np.uint8))
    image.save(f"Exercise9/{name}.png")

reconstructed = wavelet.decode(coefficients)
reconstructed = np.clip(np.round(reconstructed), 0, 255)

Image.fromarray(reconstructed.astype(np.uint8)).save(
    "Exercise9/reconstructed.png"
)

print("\nExercise 9 DWT:")
print("Original size:", original.shape)
print("LL:", LL.shape)
print("LH:", LH.shape)
print("HL:", HL.shape)
print("HH:", HH.shape)
print("Reconstruction correct?",
      np.allclose(original, reconstructed))

# Exercise 9: Find similar file sizes

for q in [60, 70, 80, 90, 100]:
    filename = f"Exercise9/jpeg2000_q{q}.jp2"

    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y",
        "-i", "Exercise8/original_gray.png",
        "-frames:v", "1",
        "-c:v", "jpeg2000",
        "-q:v", str(q),
        "-pix_fmt", "gray",
        filename
    ], check=True)

    print("JPEG2000 quality:", q)
    print("File size:", os.path.getsize(filename), "bytes")


# Exercise 9: Compare JPEG and JPEG2000

files = [
    "Exercise8/ffmpeg_q31.jpg",
    "Exercise9/jpeg2000_q100.jp2"
]

for filename in files:
    print("\nComparing:", filename)

    for metric in ["psnr", "ssim"]:
        result = subprocess.run([
            "ffmpeg", "-hide_banner",
            "-i", "Exercise8/original_gray.png",
            "-i", filename,
            "-filter_complex", metric,
            "-f", "null", "-"
        ], capture_output=True, text=True, check=True)

        for line in result.stderr.splitlines():
            if "Parsed_" + metric in line:
                print(line.strip())