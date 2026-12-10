from io import BytesIO
import math
import os
import urllib.request
import urllib.error
import json

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile, Query
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError
from PIL.Image import DecompressionBombError
from pydantic import BaseModel, Field

from services.color_translator import ColorTranslator
from services.jpeg_service import calculate_psnr, mini_jpeg_roundtrip


app = FastAPI(title="JPEG as a Service")

translator = ColorTranslator()

# Maximum number of pixels allowed in an uploaded image.
MAX_IMAGE_PIXELS = 100_000_000

# Maximum uploaded file size: 10 MB.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

# Maximum uploaded video size: 25 MB.
MAX_VIDEO_UPLOAD_BYTES = 100 * 1024 * 1024
# ---------------------------------------------------------------------
# Input models
# ---------------------------------------------------------------------

class RGBInput(BaseModel):
    r: int = Field(ge=0, le=255)
    g: int = Field(ge=0, le=255)
    b: int = Field(ge=0, le=255)


# ---------------------------------------------------------------------
# Shared image-loading helper
# ---------------------------------------------------------------------

def load_image(file: UploadFile) -> Image.Image:
    """
    Load and validate an uploaded image.
    """
    try:
        # Check the uploaded file size before decoding it.
        file.file.seek(0)
        file_data = file.file.read(MAX_UPLOAD_BYTES + 1)

        if len(file_data) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Uploaded file is too large. Maximum size is 10 MB.",
            )

        # Reset the file pointer so Pillow can read the image.
        file.file.seek(0)

        image = Image.open(file.file)

        width, height = image.size

        if width * height > MAX_IMAGE_PIXELS:
            raise HTTPException(
                status_code=400,
                detail="Image is too large. Please upload a smaller image.",
            )

        image.load()

        return image

    except HTTPException:
        raise

    except (DecompressionBombError, UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image.",
        )

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Could not load image.",
        ) from exc
    
# ---------------------------------------------------------------------
# FFmpeg container communication
# ---------------------------------------------------------------------

@app.get("/ffmpeg/health")
def ffmpeg_health():

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001"
    )

    try:
        with urllib.request.urlopen(
            f"{ffmpeg_url}/health",
            timeout=5
        ) as response:

            data = response.read().decode("utf-8")

            return {
                "api_status": "ok",
                "ffmpeg_service": data
            }

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}"
        )

# ---------------------------------------------------------------------
# 1. Health endpoint
# ---------------------------------------------------------------------

@app.get("/health")
def health_check():
    return {"status": "ok"}



# ---------------------------------------------------------------------
# 2. RGB to YUV endpoint
# ---------------------------------------------------------------------

@app.post("/color/rgb-to-yuv")
def rgb_to_yuv(data: RGBInput):

    y, u, v = translator.rgb_to_yuv(
        data.r,
        data.g,
        data.b,
    )

    return {
        "y": y,
        "u": u,
        "v": v,
    }


# ---------------------------------------------------------------------
# 3. Image resizing endpoint
# ---------------------------------------------------------------------

@app.post("/image/resize")
async def resize_image(
    file: UploadFile = File(...),
    factor: int = 2,
):

    if factor <= 0:
        raise HTTPException(
            status_code=400,
            detail="Resize factor must be positive.",
        )

    image = load_image(file)

    width, height = image.size

    new_width = max(1, width // factor)
    new_height = max(1, height // factor)

    resized = image.resize(
        (new_width, new_height),
        Image.Resampling.LANCZOS,
    )

    output = BytesIO()

    resized.save(
        output,
        format="PNG",
    )

    return Response(
        content=output.getvalue(),
        media_type="image/png",
    )


# ---------------------------------------------------------------------
# 4. Chroma subsampling endpoint
# ---------------------------------------------------------------------

@app.post("/image/chroma")
async def chroma_subsampling(
    file: UploadFile = File(...),
    subsampling: str = "4:2:0",
):

    options = {
        "4:4:4": 0,
        "4:2:2": 1,
        "4:2:0": 2,
    }

    if subsampling not in options:
        raise HTTPException(
            status_code=400,
            detail="Subsampling must be 4:4:4, 4:2:2 or 4:2:0.",
        )

    image = load_image(file).convert("RGB")

    output = BytesIO()

    image.save(
        output,
        format="JPEG",
        quality=95,
        subsampling=options[subsampling],
    )

    return Response(
        content=output.getvalue(),
        media_type="image/jpeg",
    )


# ---------------------------------------------------------------------
# 5. Mini-JPEG endpoint
# ---------------------------------------------------------------------

@app.post("/jpeg/encode")
async def jpeg_encode(
    file: UploadFile = File(...),
    quality: int = 50,
):

    if not 1 <= quality <= 100:
        raise HTTPException(
            status_code=400,
            detail="Quality must be between 1 and 100.",
        )

    image = load_image(file).convert("L")

    width, height = image.size

    # Mini-JPEG processes complete 8x8 blocks.
    new_width = width - (width % 8)
    new_height = height - (height % 8)

    if new_width == 0 or new_height == 0:
        raise HTTPException(
            status_code=400,
            detail="Image is too small to process.",
        )

    image = image.crop(
        (0, 0, new_width, new_height)
    )

    pixels = np.asarray(image)

    try:
        reconstructed, pairs = mini_jpeg_roundtrip(
            pixels,
            quality,
        )

        psnr = calculate_psnr(
            pixels,
            reconstructed,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not process image: {exc}",
        ) from exc

    return {
        "raw_input_bytes": int(pixels.nbytes),
        "raw_reconstructed_bytes": int(reconstructed.nbytes),
        "rle_pairs": int(pairs),
        "psnr": None if not math.isfinite(psnr) else float(psnr),
        "quality": quality,
        "width": int(pixels.shape[1]),
        "height": int(pixels.shape[0]),
    }


# ---------------------------------------------------------------------
# 6. JPEG vs JPEG2000 battle endpoint
# ---------------------------------------------------------------------

@app.post("/battle")
def battle(
    file: UploadFile = File(...),
    target_size: int = Query(..., gt=0),
):
    """
    Compare JPEG and JPEG2000 compression for an uploaded image.

    The image is validated by FastAPI and then forwarded
    to the FFmpeg container for processing.
    """

    # 1. Validate the uploaded image.
    load_image(file)

    # 2. Read the original image bytes.
    file.file.seek(0)
    image_data = file.file.read()

    # 3. Get the FFmpeg service URL.
    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    # 4. Build the request to FFmpeg.
    request = urllib.request.Request(
        f"{ffmpeg_url}/battle?target_size={target_size}",
        data=image_data,
        headers={
            "Content-Type": file.content_type or "application/octet-stream",
        },
        method="POST",
    )

    # 5. Send the image and receive the comparison.
    try:
        with urllib.request.urlopen(
            request,
            timeout=120,
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

            return result

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="FFmpeg returned an invalid JSON response.",
        ) from exc

# ---------------------------------------------------------------------
# 7. Video resizing endpoint
# ---------------------------------------------------------------------

@app.post("/video/resize")
async def resize_video_endpoint(
    file: UploadFile = File(...),
    width: int = Query(..., ge=2, le=3840),
    height: int = Query(..., ge=2, le=2160),
):
    """Resize an uploaded video using the FFmpeg service."""

    # Ensure dimensions are even for H.264 encoding.
    if width % 2 != 0 or height % 2 != 0:
        raise HTTPException(
            status_code=400,
            detail="Width and height must be even numbers.",
        )

    # Read and validate the uploaded video.
    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    # Get the FFmpeg service URL.
    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    # Forward the video to the FFmpeg service.
    request = urllib.request.Request(
        f"{ffmpeg_url}/video/resize?width={width}&height={height}",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            resized_video = response.read()

            return Response(
                content=resized_video,
                media_type="video/mp4",
                headers={
                    "Content-Disposition":
                        'attachment; filename="resized_video.mp4"',
                },
            )

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

# ---------------------------------------------------------------------
# 8. Video chroma subsampling endpoint
# ---------------------------------------------------------------------

@app.post("/video/chroma")
async def video_chroma_endpoint(
    file: UploadFile = File(...),
    subsampling: str = Query(..., pattern="^(444|422|420)$"),
):
    """Change the chroma subsampling of an uploaded video."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/chroma?subsampling={subsampling}",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            chroma_video = response.read()

            return Response(
                content=chroma_video,
                media_type="video/mp4",
                headers={
                    "Content-Disposition":
                        f'attachment; filename="video_{subsampling}.mp4"',
                },
            )

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc


# ---------------------------------------------------------------------
# 9. Video metadata endpoint
# ---------------------------------------------------------------------

@app.post("/video/info")
async def video_info_endpoint(
    file: UploadFile = File(...),
):
    """Extract technical metadata from an uploaded video."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/info",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            metadata = json.loads(response.read().decode("utf-8"))
            return metadata

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

# ---------------------------------------------------------------------
# 10. Video container endpoint
# ---------------------------------------------------------------------

@app.post("/video/container")
async def video_container_endpoint(
    file: UploadFile = File(...),
):
    """Create a 20-second MP4 with three audio tracks."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/container",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            output_data = response.read()

            return Response(
                content=output_data,
                media_type="video/mp4",
                headers={
                    "Content-Disposition":
                        'attachment; filename="bbb_20s.mp4"',
                },
            )

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

# ---------------------------------------------------------------------
# 11. Video track counter endpoint - S2 Exercise 6
# ---------------------------------------------------------------------

@app.post("/video/tracks")
async def video_tracks_endpoint(
    file: UploadFile = File(...),
):
    """Count the tracks and identify their types and codecs."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/tracks",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            tracks = json.loads(response.read().decode("utf-8"))
            return tracks

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail="Invalid JSON response from FFmpeg service.",
        ) from exc

# ---------------------------------------------------------------------
# 12. Macroblocks and motion vectors - S2 Exercise 7
# ---------------------------------------------------------------------

@app.post("/video/motion")
async def video_motion_endpoint(
    file: UploadFile = File(...),
):
    """Return a video showing block boundaries and motion vectors."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/motion",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            output_data = response.read()

            return Response(
                content=output_data,
                media_type="video/mp4",
                headers={
                    "Content-Disposition":
                        'attachment; filename="bbb_motion.mp4"',
                },
            )

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

# ---------------------------------------------------------------------
# 13. YUV histogram - S2 Exercise 8
# ---------------------------------------------------------------------

@app.post("/video/histogram")
async def video_histogram_endpoint(
    file: UploadFile = File(...),
):
    """Return a video showing the YUV histogram."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/histogram",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            output_data = response.read()

            return Response(
                content=output_data,
                media_type="video/mp4",
                headers={
                    "Content-Disposition":
                        'attachment; filename="bbb_histogram.mp4"',
                },
            )

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

# ---------------------------------------------------------------------
# 14. GOP explorer - S2 Exercise 9
# ---------------------------------------------------------------------

@app.post("/video/gop")
async def video_gop_endpoint(
    file: UploadFile = File(...),
):
    """Return the frame type sequence and encoded frame sizes."""

    video_data = file.file.read(MAX_VIDEO_UPLOAD_BYTES + 1)

    if not video_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty.",
        )

    if len(video_data) > MAX_VIDEO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 100 MB upload limit.",
        )

    ffmpeg_url = os.getenv(
        "FFMPEG_URL",
        "http://ffmpeg:8001",
    )

    request = urllib.request.Request(
        f"{ffmpeg_url}/video/gop",
        data=video_data,
        headers={
            "Content-Type": file.content_type or "video/mp4",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            gop = json.loads(response.read().decode("utf-8"))
            return gop

    except urllib.error.HTTPError as exc:
        error_detail = exc.read().decode(
            "utf-8",
            errors="replace",
        )

        raise HTTPException(
            status_code=502,
            detail=f"FFmpeg service error: {error_detail}",
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not communicate with FFmpeg service: {exc}",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail="Invalid JSON response from FFmpeg service.",
        ) from exc

