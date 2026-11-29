# S1 – Build Your Own JPEG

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