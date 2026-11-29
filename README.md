# SEMINAR 1 – Build Your Own JPEG

Building our own JPEG, first seminar of Sistemes de Codificació d'Àudio i Vídeo.

## 1st Exercise

We installed FFmpeg via Homebrew on Mac, since it's what we have always been using for installing dependencies on my Mac.

## 2nd Exercise

Here we searched for the RGB to YUV conversion formulas and vice versa. We used the equations we found in [this reference](https://www.computerlanguage.com/results.php?definition=YUV%2FRGB+conversion+formulas).

We implemented a test to see if it worked, and it worked perfectly.

## 3rd Exercise

Once we subsampled the image with FFmpeg using the given formats, we saw that the 4:4:4 image is the largest, while 4:2:0 is the smallest. As we have seen, subsampling the images reduces their file size, even though in this case the difference was minimal.

We performed the experiment of blurring only the chroma (U, V) heavily and then blurring only the luma (Y) with FFmpeg by using `extractplanes` / `mergeplanes` as hinted. After blurring the chroma components (U and V), we saw that the image only became a bit blurry, whereas when we blurred the luma component (Y), the image became much more blurry.

From the results, we can see that chroma subsampling is a better way to reduce the size of an image without significantly affecting its perceived quality than subsampling the luma component. We then investigated why this is the case and found that JPEG and video codecs use chroma subsampling because human vision is more sensitive to luminance details than to chrominance details, as we also observed in our experiment.

## 4th Exercise

We searched which scaling algorithm FFmpeg uses by default and found on Stack Overflow that when using `-vf`, the default scaling algorithm is bicubic, and when using `-filter_complex`, the default scaling algorithm is bilinear.

[Stack Overflow – What is the scaling algorithm of the FFmpeg scale filter?](https://stackoverflow.com/questions/47824857/what-is-the-scaling-algorithm-of-the-ffmpeg-scale-filter)

We found a reference mentioning the use of `-vf scale=1920x1080:flags=lanczos`, so we decided to try the Lanczos scaling algorithm using `-sws_flags lanczos`. After comparing both images, we found that they looked almost the same, with visual differences being very subtle and almost imperceptible, at least in our example.

## 5th Exercise

We implemented the zigzag and inverse zigzag functions to convert an 8x8 matrix into a list and back. We tested them using a matrix with values from 0 to 63, which we created manually, and then checked if we recovered the original matrix correctly.
We use zigzag ordering because it places low-frequency DCT coefficients first and high-frequency coefficients last. After quantization, many high-frequency coefficients become zero, allowing run-length encoding to compress the data more efficiently.

## 6th Exercise

We created a JPEGBlock class to apply the DCT and inverse DCT to an 8x8 block using scipy.

We also implemented quantization using the standard JPEG luminance table, with a quality factor between 1 and 100.
We tested the code with three different quality factors: 90, 50 and 10.
The results showed that lowering the quality increases the number of zero coefficients in the high-frequency area:

- Quality 90: 12/16 zeros, mean absolute error of 1.1875.
- Quality 50: 13/16 zeros, mean absolute error of 11.0781.
- Quality 10: 15/16 zeros, mean absolute error of 16.1406.

We can see that lower quality factors remove more high-frequency information, which helps compression but also increases the reconstruction error.

For reference, we checked this [Stack Overflow post](https://stackoverflow.com/questions/74788133/jpeg-python-8x8-window-dct-and-quantisation-process), which explains DCT and quantization using the standard JPEG luminance table.

We also used the [SciPy documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.dctn.html) as a reference for the DCT functions.

## 7th Exercise

We implemented a simple Run-Length Encoding (RLE) class with two methods: encode() and decode().

The encoder groups consecutive repeated values into pairs containing the value and the number of repetitions. The decoder uses these pairs to reconstruct the original list.

First, we tested it with a simple list containing repeated values, and the reconstruction worked correctly.
Then, we tested RLE using the quantized DCT coefficients from exercise 6, ordered with the zigzag function from exercise 5.
We obtained 19 RLE pairs from the original 64 values, and the decoder reconstructed the original sequence correctly.
This shows how RLE can be useful after JPEG quantization and zigzag ordering, especially because many high-frequency coefficients become zero.

## 8th Exercise

We combined the previous exercises to create a simple JPEG encoder using DCT, quantization, zigzag and RLE.
We tested it with three quality factors:

- Quality 90: 14086 RLE pairs, 43.14 dB PSNR.
- Quality 50: 5527 RLE pairs, 36.93 dB PSNR.
- Quality 10: 2366 RLE pairs, 31.38 dB PSNR.

We also compared it with FFmpeg using `-q:v 2`, `10` and `31`, obtaining file sizes of 7546, 2577 and 1535 bytes respectively.
As expected, stronger compression reduces image quality. FFmpeg produces actual compressed JPEG files, while our implementation only counts RLE pairs.

For reference, we consulted the [FFmpeg documentation](https://ffmpeg.org/ffmpeg.html) and the [JPEG compression explanation](https://en.wikipedia.org/wiki/JPEG).


## 9th Exercise

We implemented a simple DWT encoder and decoder using PyWavelets and displayed the four subbands (LL, LH, HL, HH). The reconstruction worked correctly.

We also compared JPEG and JPEG2000 using FFmpeg with similar file sizes:

- JPEG: 1535 bytes, 31.97 dB PSNR, 0.8383 SSIM.
- JPEG2000: 1551 bytes, 34.34 dB PSNR, 0.9078 SSIM.

JPEG2000 performed better, showing fewer blocking artifacts, while JPEG had more visible pixelation.
Even though JPEG2000 achieves better compression quality in our test, JPEG is still more popular because it is widely supported and compatible with almost every device and application.

For reference, we used the [PyWavelets documentation](https://pywavelets.readthedocs.io/en/latest/) and the [FFmpeg documentation](https://ffmpeg.org/ffmpeg.html).