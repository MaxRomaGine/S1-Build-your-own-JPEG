import subprocess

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