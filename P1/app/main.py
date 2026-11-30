from io import BytesIO
import math
import os
import urllib.request
import urllib.error

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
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

    Returns a fully loaded PIL Image so the file can be safely
    processed after loading.
    """
    try:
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