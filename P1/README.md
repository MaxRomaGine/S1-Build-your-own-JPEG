# P1 – Ship it! JPEG as a Service

## Project Overview

This project extends the JPEG image-processing functionality developed in Seminar 1 (S1) into a service-based application using FastAPI and Docker.

The application provides an HTTP API for image processing, color conversion, Mini-JPEG encoding and JPEG vs JPEG2000 comparison.

The project is organized into two main services:

- **API service:** A FastAPI application that handles HTTP requests, validates uploaded images and executes the image-processing operations.
- **FFmpeg service:** A separate Python HTTP server that uses FFmpeg to perform JPEG and JPEG2000 encoding and calculate image-quality metrics.

Both services run in separate Docker containers and communicate through the Docker Compose network.

## Architecture

The following diagram illustrates the application architecture, its main components and the communication between the API and FFmpeg services.

![Project Architecture](images/architecture.png)

## Project Structure

```text
P1/
├── app/
│   └── main.py
├── services/
│   ├── color_translator.py
│   ├── jpeg_block.py
│   ├── jpeg_service.py
│   ├── rle.py
│   └── wavelet_codec.py
├── ffmpeg/
│   ├── Dockerfile
│   └── server.py
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   └── test_migration.py
├── images/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
├── PROMPTS.md
├── AI_REVIEW.md
└── AI_ATTACKS.md
```

## Running the Project

### Requirements

- Docker Desktop
- Docker Compose

### Starting the services

From the `P1` directory, build and start both containers:

```bash
docker compose up --build -d
```

Check that both services are running:

```bash
docker compose ps
```

The API is available at:

- API: http://localhost:8000
- Interactive documentation (Swagger UI): http://localhost:8000/docs
- OpenAPI specification: http://localhost:8000/openapi.json

### Stopping the services

```bash
docker compose down
```

## API Endpoints

The application exposes the following endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks whether the API is running. |
| GET | `/ffmpeg/health` | Checks communication with the FFmpeg service. |
| POST | `/color/rgb-to-yuv` | Converts RGB values into YUV. |
| POST | `/image/resize` | Resizes an uploaded image. |
| POST | `/image/chroma` | Applies JPEG chroma subsampling. |
| POST | `/jpeg/encode` | Executes the Mini-JPEG encoding pipeline. |
| POST | `/battle` | Compares JPEG and JPEG2000 compression. |
| POST | `/video/resize` | Resizes an uploaded video using FFmpeg. |
| POST | `/video/chroma` | Changes the chroma subsampling of an uploaded video (4:4:4, 4:2:2 or 4:2:0). |
| POST | `/video/info` | Extracts technical metadata from an uploaded video using FFprobe. |
| POST | `/video/container` | Creates a 20-second MP4 containing three audio tracks. |
| POST | `/video/tracks` | Counts video container tracks and identifies their types and codecs. |
| POST | `/video/motion` | Generates a video with block boundaries and motion-vector overlays. |
| POST | `/video/histogram` | Generates a video showing the Y, U and V histograms. |
| POST | `/video/gop` | Returns the frame type sequence and encoded frame sizes. |

### 1. API Health Check

Checks whether the FastAPI application is running.

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

### 2. FFmpeg Health Check

Checks whether the API can communicate with the FFmpeg container and retrieve its version.

```bash
curl http://localhost:8000/ffmpeg/health
```

### 3. RGB to YUV Conversion

Converts RGB values into YUV.

**Input:** RGB values as JSON.

```bash
curl -X POST http://localhost:8000/color/rgb-to-yuv \
  -H "Content-Type: application/json" \
  -d '{"r": 255, "g": 0, "b": 0}'
```

**Output:** JSON containing the Y, U and V components.

### 4. Image Resizing

Uploads an image and resizes it using the specified factor.

**Input:** Image file and resize factor.

```bash
curl -X POST "http://localhost:8000/image/resize?factor=2" \
  -F "file=@images/test.JPG" \
  --output resized.png
```

The factor determines how much the original dimensions are divided. For example, a factor of 2 produces an image with half the original width and height.

**Output:** Resized PNG image.

### 5. Chroma Subsampling

Uploads an image and applies the selected JPEG chroma subsampling mode.

Available modes:

- `4:4:4`
- `4:2:2`
- `4:2:0`

**Input:** Image file and subsampling mode.

```bash
curl -X POST "http://localhost:8000/image/chroma?subsampling=4:2:0" \
  -F "file=@images/test.JPG" \
  --output chroma.jpg
```

**Output:** JPEG image with the selected chroma subsampling.

### 6. Mini-JPEG Encoding

Uploads an image and executes the Mini-JPEG processing pipeline.

**Input:** Image file and quality value (1–100).

```bash
curl -X POST "http://localhost:8000/jpeg/encode?quality=50" \
  -F "file=@images/test.JPG"
```

**Output:** JSON containing:

- Original raw image size.
- Reconstructed image size.
- Number of RLE pairs.
- PSNR.
- Encoding quality.
- Processed image dimensions.

### 7. JPEG vs JPEG2000 Battle

Compares JPEG and JPEG2000 compression for an uploaded image using a target file size.

**Input:** Image file and target size in bytes.

```bash
curl -X POST "http://localhost:8000/battle?target_size=50000" \
  -F "file=@images/test.JPG"
```

**Output:** JSON containing the resulting file size, size difference, selected quality, PSNR and SSIM for both codecs.

The endpoint communicates with the FFmpeg container, which performs the encoding and calculates the image-quality metrics.

## Exercise 1 – FastAPI

In this exercise, a basic FastAPI application was implemented and containerized using Docker.

The application exposes a health-check endpoint to verify that the server is running.

### Implemented endpoint

- `GET /health`: Returns a JSON response indicating that the application is running.

The FastAPI application also provides interactive API documentation through Swagger UI.

### Running the application

Build the Docker image from the `P1` directory:

```bash
docker build -t jpeg-api .
```

Run the container:

```bash
docker run -p 8000:8000 jpeg-api
```

The application can then be accessed at:

- Health check: [http://localhost:8000/health](http://localhost:8000/health)
- API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)

### Results

The application was successfully tested inside the Docker container. The `/health` endpoint returned the expected JSON response, and the Swagger documentation was accessible.

![FastAPI documentation running inside Docker](images/docker-docs.png)

![Health endpoint response](images/health-check.png)

---
## Exercise 2 – FFmpeg Docker Container

In this exercise, a Docker container was created to run FFmpeg, a multimedia processing tool.

The container uses `python:3.12-slim` as its base image and installs FFmpeg using the system package manager.

### Dockerfile

The Dockerfile is located in `ffmpeg/Dockerfile` and uses:

```dockerfile
FROM python:3.12-slim
```

FFmpeg is installed using APT, avoiding unnecessary recommended packages and removing the package lists afterwards to reduce image size.

### Building the image

From the `P1` directory:

```bash
docker build -t ffmpeg-container ./ffmpeg
```

### Testing FFmpeg

To verify that FFmpeg is installed and available inside the container:

```bash
docker run ffmpeg-container ffmpeg -version
```

The command successfully returned the FFmpeg version and build configuration.

### Results

FFmpeg was successfully executed inside the Docker container.

![FFmpeg version running inside Docker](images/ffmpeg-version.png)

## Exercise 3 – Migration of S1

In this exercise, the code developed during Seminar 1 was migrated into a more modular project structure. The functionality was separated into different modules to improve organization, maintainability and testing.

### Project structure

- `app/`: Contains the FastAPI application.
- `services/`: Contains the migrated classes and processing functions.
- `tests/`: Contains the tests used to verify the migrated code.

The original functionality was separated into the following modules:

- `color_translator.py`: Color conversion, image resizing and zigzag operations.
- `jpeg_block.py`: DCT, quantization and inverse DCT operations.
- `rle.py`: Run-Length Encoding and decoding.
- `wavelet_codec.py`: Haar wavelet decomposition and reconstruction.
- `jpeg_service.py`: PSNR calculation, Mini-JPEG processing, wavelet image saving and FFmpeg-related operations.

### Running the tests

From the `P1` directory, run:

```bash
python -m pytest -v tests/
```

The tests cover the migrated functionality, including color conversion, resizing, zigzag operations, JPEG encoding and decoding, RLE, wavelet processing, PSNR, Mini-JPEG reconstruction and FFmpeg-related functions.

The migration was verified by running the test suite, with all 33 tests passing.

### Results

The migrated implementation was successfully verified using pytest. All 33 tests passed, confirming the functionality of the migrated modules and their tested behavior.

![Migration test results](images/tests-passed.png)

---

## Exercise 4 – Four API Endpoints

In this exercise, four endpoints were implemented in the FastAPI application to provide image processing and Mini-JPEG functionality through the API.

### Implemented endpoints

- `POST /color/rgb-to-yuv`: Receives RGB values as JSON and returns their YUV representation.
- `POST /image/resize`: Receives an uploaded image and returns a resized version.
- `POST /image/chroma`: Receives an uploaded image and applies JPEG chroma subsampling using the selected mode.
- `POST /jpeg/encode`: Receives an image and runs the Mini-JPEG processing pipeline, returning metrics including PSNR and the number of RLE pairs.

### Testing

Each endpoint was manually tested through the interactive FastAPI documentation at `/docs`. The endpoints were executed individually to verify their responses.

### Results

The following screenshots document the tests performed through Swagger UI:

#### RGB to YUV

![RGB to YUV endpoint test](images/ex4-rgb-to-yuv.png)

#### Image Resize

![Image resize endpoint test](images/ex4-resize.png)

#### Chroma Subsampling

![Chroma subsampling endpoint test](images/ex4-chroma.png)

#### Mini-JPEG Encoding

![Mini-JPEG endpoint test](images/ex4-jpeg-encode.png)

### Automated API Testing

Automated tests were implemented using `pytest` and FastAPI's `TestClient` to verify the functionality of the API endpoints.

The tests cover:

- **Health endpoint:** Verifies that the API returns the expected status.
- **RGB to YUV:** Checks the returned YUV values and validates that out-of-range RGB inputs are rejected.
- **Image resizing:** Verifies that the image is resized correctly and that invalid resize factors are rejected.
- **Chroma subsampling:** Checks that the endpoint returns a valid JPEG image and rejects unsupported subsampling modes.
- **Mini-JPEG encoding:** Verifies the returned metrics and checks the handling of invalid quality values and images that are too small.

A `conftest.py` file was added to configure the project root in the Python import path, allowing the tests to import the application and processing services correctly.

The tests were executed using:

```bash
python3 -m pytest tests/test_api.py -v
```
#### Automated Test Results

The API was also verified using automated tests with `pytest`. All 10 tests passed successfully.

![Automated API tests](images/ex4-pytest.png)

---

## Exercise 5 – Docker Compose

In this exercise, Docker Compose was used to launch two containers and enable communication between them.

### Architecture

The project uses two services:

- **API:** The existing FastAPI application.
- **FFmpeg:** A separate container containing FFmpeg and a small HTTP server implemented in Python.

Docker Compose manages both services and creates a network through which the API can communicate with the FFmpeg container.

The API communicates with the FFmpeg service using HTTP requests through the service name `ffmpeg`, on port `8001`.

### Docker Compose

Both services are configured in `docker-compose.yml` and can be launched together using:

```bash
docker compose up --build
```

### Docker Compose Verification

Both containers were successfully launched using Docker Compose. Their status was checked using `docker compose ps`.

Communication between the API and FFmpeg containers was also verified by calling:

```bash
curl http://localhost:8000/ffmpeg/health
```

The API forwarded the request to the FFmpeg container, which executed `ffmpeg -version` and returned the version information.

The following screenshot shows both containers running and the successful communication between them.

![Docker Compose verification](images/ex5-docker-compose-verification.png)


### Docker Compose Startup

The following screenshot shows the Docker Compose startup process for the two services.

![Docker Compose startup](images/ex5-docker-compose-up.png)

### Communication Method Justification

When choosing the method we decided to chose HTTP communication because our application is already structured as an API, so communicating with a separate FFmpeg service through HTTP fits easier in the project and its cleaner and makes the project more centered we think.

---

## Exercise 6 – JPEG vs JPEG2000 as a Service

In this exercise, the JPEG vs JPEG2000 comparison developed in Seminar 1 (Exercise 9) was converted into a service using FastAPI and Docker.

The user uploads an image and specifies a target file size. The application forwards the image to a separate FFmpeg container, which encodes it using both JPEG and JPEG2000 and calculates the corresponding PSNR and SSIM metrics.

### Architecture

The implementation uses two Docker services:

- **API service:** Receives HTTP requests through FastAPI, validates the uploaded image and forwards it to FFmpeg.
- **FFmpeg service:** Performs the JPEG and JPEG2000 encoding, searches for the closest available file size and calculates image-quality metrics.

The containers communicate through the Docker Compose network. The API accesses the FFmpeg service using the `FFMPEG_URL` environment variable (`http://ffmpeg:8001`).

### Implemented endpoint

`POST /battle?target_size=<bytes>`

**Input:**
- `file`: Image uploaded as a multipart file.
- `target_size`: Desired output file size in bytes.

**Output:**

A JSON response containing:
- Requested target size.
- Resulting file size for each codec.
- Difference between the resulting and target sizes.
- Whether the target size was reached.
- Selected encoding quality.
- PSNR and SSIM values for each codec.

### Running the services

From the `P1` directory:

```bash
docker compose up -d --build
```

Check the running containers:

```bash
docker compose ps
```

The API documentation is available at:

<http://localhost:8000/docs>

### Testing the endpoint

The endpoint was tested using Swagger UI and the following terminal command:

```bash
curl -X POST "http://localhost:8000/battle?target_size=50000" \
  -F "file=@images/test.JPG"
```

The test image was `test.JPG`, with a resolution of 2592 × 3888 pixels. The requested target size was 50,000 bytes.

### Results

The endpoint successfully returned HTTP `200 OK` with the following JSON response:

```json
{
  "target_size_bytes": 50000,
  "jpeg": {
    "file_size_bytes": 228808,
    "target_size_difference_bytes": 178808,
    "target_size_reached": false,
    "quality": 31,
    "psnr": 35.047328,
    "ssim": 0.88024
  },
  "jpeg2000": {
    "file_size_bytes": 91291,
    "target_size_difference_bytes": 41291,
    "target_size_reached": false,
    "quality": 100,
    "psnr": 34.391857,
    "ssim": 0.881329
  }
}
```

![Successful JPEG vs JPEG2000 API response](images/ex6-battle-success.png)

Neither codec reached the requested target size with the tested quality settings. However, JPEG2000 produced a smaller file and came closer to the requested size.

JPEG achieved a slightly higher PSNR (35.047328 compared with 34.391857), whereas JPEG2000 achieved a slightly higher SSIM (0.881329 compared with 0.88024).

The results demonstrate that JPEG2000 achieved a substantially smaller file size for this image, while maintaining very similar image-quality measurements.

### Conclusion

The `/battle` endpoint was successfully implemented and tested. FastAPI correctly communicates with the FFmpeg container, and both codecs are processed successfully. The service returns the requested comparison metrics in JSON format, including information indicating whether the target file size was reached.

---

## Exercise 7 – Automated Testing and Code Coverage

In this exercise, automated tests were extended to cover the FastAPI endpoints, including the JPEG vs JPEG2000 comparison endpoint implemented in Exercise 6.

The tests use `pytest` and FastAPI's `TestClient` to verify the API responses, input validation and error handling.

### Testing the API endpoints

The existing API tests were kept, and six additional tests were implemented for `POST /battle`.

The new tests cover:

- **Successful battle:** Verifies that the endpoint correctly returns the comparison results received from the FFmpeg service.
- **Invalid image:** Checks that invalid image uploads are rejected.
- **Invalid target size:** Verifies that non-positive target sizes are rejected.
- **FFmpeg HTTP error:** Checks that HTTP errors returned by the FFmpeg service are handled correctly.
- **FFmpeg connection error:** Verifies that connection failures are converted into an HTTP 502 response.
- **Invalid FFmpeg response:** Checks that malformed JSON responses from FFmpeg are handled correctly.

The FFmpeg communication was mocked in these tests, allowing the API's behaviour to be tested independently of the actual encoding process.

### Running the tests inside Docker

The tests were executed inside the API container using Docker Compose:

```bash
docker compose run --rm api pytest tests/test_api.py -v
```

The API test suite collected 16 tests, and all 16 passed successfully.

The complete test suite, including the migrated S1 tests, was executed together with code coverage:

```bash
docker compose run --rm api pytest \
  --cov=app \
  --cov=services \
  --cov-report=term-missing
```

### Results

The complete test suite collected **49 tests**, all of which passed successfully.

The final coverage results were:

| Module | Coverage |
|---|---:|
| app/main.py | 88% |
| services/color_translator.py | 100% |
| services/jpeg_block.py | 100% |
| services/jpeg_service.py | 95% |
| services/rle.py | 100% |
| services/wavelet_codec.py | 100% |
| **Total** | **94%** |

The total coverage exceeded the required 70%.

![Automated tests and code coverage results](images/tests2.png)

### Testing corrections and verification

During testing, the new `/battle` tests were initially not being collected inside Docker because the API image contained an older copy of the test files.

The API image was rebuilt to include the updated tests. The test collection was checked again inside the container, and all six new tests were successfully executed.

The final test run confirmed that all 49 tests passed and that the project achieved 94% total code coverage.

### Conclusion

The automated test suite successfully verifies the API endpoints and the migrated S1 functionality. The tests run inside Docker Compose, and the final coverage of 94% exceeds the required 70% threshold.

### AI-generated test validation

AI was used to help generate additional tests for the `/battle` endpoint. The generated tests were reviewed and adapted to the actual API implementation before execution.

All 49 tests passed, achieving 94% total code coverage.

No specific incorrect AI-generated test requiring a separate correction was encountered during this exercise.

## Exercise 8 – README and Architecture

In this exercise, the project documentation was extended to describe the complete application architecture and provide instructions for running and using the service.

### Architecture Diagram

A Mermaid architecture diagram was generated from the project implementation and checked against the actual code.

The diagram represents:

- The FastAPI application and its endpoints.
- The processing modules contained in `services/`.
- The separate FFmpeg container and its HTTP server.
- The communication between both containers through the Docker Compose network.
- The JPEG and JPEG2000 processing and image-quality calculations.

### Documentation

The README was extended with:

- An overview of the project and its main components.
- The project directory structure.
- Requirements and instructions for starting and stopping the Docker services.
- A description of all available API endpoints.
- `curl` examples showing how to send requests to every endpoint.

The commands and endpoint descriptions were checked against the actual FastAPI implementation and Docker Compose configuration.

### Conclusion

The README provides an overview of the system architecture and explains how to build, run and interact with the application. It is intended to allow someone unfamiliar with the project to understand its components and use the API independently.

---

## Exercise 9 – AI Infrastructure Review

In this exercise, the Docker infrastructure was reviewed with AI to identify improvements related to container security, image size, layer caching and service reliability.

### Improvements implemented

The following changes were made:

- **Non-root users:** Both the API and FFmpeg containers now run using dedicated non-root users, reducing unnecessary privileges.
- **Optimized FFmpeg installation:** Used `--no-install-recommends` to avoid installing unnecessary packages.
- **Health checks:** Added a health check to the FFmpeg service so that the API only starts after FFmpeg is healthy.
- **Docker layer caching:** Preserved the existing dependency installation order to avoid reinstalling Python dependencies whenever application code changes.

Some suggestions, such as switching to Alpine images, removing tests from the API image and introducing multi-stage builds, were rejected because they could introduce compatibility issues or unnecessary complexity.

### Image size comparison

The images were measured before and after the improvements:

| Image | Before | After |
|---|---:|---:|
| API | 133 MB | 130 MB |
| FFmpeg | 272 MB | 208 MB |
| **Total** | **405 MB** | **338 MB** |

The combined image content size decreased by approximately **16.5% (67 MB)**.

### Verification

After rebuilding the containers:

- Both services started successfully.
- Both containers were verified to run as non-root users.
- The FFmpeg health check worked correctly.
- All 49 automated tests passed.
- Total code coverage remained at 94%.

For a detailed explanation of the AI suggestions, accepted and rejected decisions, and verification results, see [AI_REVIEW.md](AI_REVIEW.md).

## Exercise 10 – AI as Attacker

In this exercise, AI was used to identify potential vulnerabilities and robustness issues in the API. Several attacks were then performed against the running Dockerized application.

### Attacks performed

The following scenarios were tested:

- **Corrupt images:** Invalid image files were uploaded. The API correctly rejected them with HTTP 400.
- **Path traversal:** An image was uploaded using the filename `../../etc/passwd`. The API processed the image without using the filename as a filesystem path. No path traversal vulnerability was demonstrated.
- **Oversized uploads:** A 30 MB file was uploaded. This revealed that the API did not have an explicit upload-size limit.
- **Excessive image dimensions:** Images at and above the configured 100-million-pixel limit were tested. The API accepted the image at the limit and rejected the image exceeding it.
- **Concurrent requests:** 100 simultaneous resize requests were sent. All returned HTTP 200.

### Security improvement

The missing upload-size validation was addressed by introducing a maximum upload size of 10 MB in the shared image-loading function.

The size check is performed in the shared image-loading function before image decoding. It limits the amount of uploaded file data read for processing, although it does not impose a complete network-level HTTP request-body limit.

Files exceeding this limit are now rejected with HTTP 413 (Payload Too Large).

The fix was verified with additional requests:
- Normal image: HTTP 200.
- Large valid image within the configured limits: HTTP 200.
- 30 MB upload: HTTP 413.

**Commit:** `46c9186` – Add upload size limit to image endpoints.

### Regression testing

After implementing the fix, the complete test suite was executed inside Docker:

```bash
docker compose run --rm api pytest --cov=app --cov=services --cov-report=term-missing
```

Results:
- 49 tests passed.
- Total code coverage: 94%.
- `app/main.py` coverage: 88%.

A detailed record of the attacks, results and fix is available in [AI_ATTACKS.md](AI_ATTACKS.md).

--

# S2 – MPEG-4 Lab

This project extends the original JPEG processing service developed in P1 with video and audio processing capabilities using FFmpeg and FFprobe.

The S2 lab explores different aspects of the MPEG-4 format, including:

- Video resolution and chroma subsampling.
- Video metadata extraction using FFprobe.
- MP4 containers and multiple audio tracks.
- Video tracks and stream inspection.
- Macroblocks and motion vectors.
- YUV histograms.
- GOP structure and frame types (I, P and B frames).
- AI-assisted development and evaluation.

### Architecture

The project maintains its existing two-service architecture:

- **FastAPI service:** Handles HTTP requests, uploads, validation and API responses.
- **FFmpeg service:** Executes FFmpeg and FFprobe commands for multimedia processing.

The services communicate through HTTP using Docker Compose.

### AI-assisted development

An `AI_CONTEXT.md` file documents the project's architecture, coding conventions, testing practices and development guidelines.

As part of Exercise 1, two AI-assisted implementations were compared: one developed without project context and another provided with `AI_CONTEXT.md`.

The experiment and code inspection results are documented in `PROMPTS.md`.

### Project status

S2 exercises are being implemented incrementally. Each exercise includes its implementation, relevant tests and verification evidence.


---

## Exercise 2 – Video Resolution

In this exercise, a video-resizing endpoint was implemented using FastAPI and the separate FFmpeg service.

The endpoint receives an uploaded video and the desired output dimensions. FastAPI forwards the video to the FFmpeg container, which performs the conversion and returns the resulting MP4 file.

### Implemented endpoint

`POST /video/resize?width=<width>&height=<height>`

**Input:**
- `file`: Uploaded video.
- `width`: Desired output width.
- `height`: Desired output height.

**Output:**

An MP4 video resized to the requested dimensions.

The implementation uses H.264 encoding for the video stream and copies the original audio stream without re-encoding it.

### Validation

The endpoint validates:

- Video dimensions must be within the supported range.
- Width and height must be even numbers.
- Empty video uploads are rejected.
- Video uploads are limited to 100 MB.

The video-specific upload limit is separate from the existing image upload limits.

### Testing

The endpoint was tested using the Big Buck Bunny video.

The Docker services were started using:

```bash
docker compose up --build -d
```

The endpoint was tested using:

```bash
curl -X POST "http://localhost:8000/video/resize?width=640&height=360" \
  -F "file=@videos/big_buck_bunny.mp4" \
  --output videos/big_buck_bunny_640x360.mp4
```

The resulting video was inspected using FFprobe:

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height \
  -of default=noprint_wrappers=1 \
  videos/big_buck_bunny_640x360.mp4
```

### Results

The original Big Buck Bunny video had a resolution of 320 × 180 pixels and a file size of approximately 62 MB.

The endpoint successfully generated a resized MP4 file with the following properties:

| Property | Result |
|---|---|
| Video codec | H.264 |
| Original resolution | 320 × 180 |
| Output resolution | 640 × 360 |
| Original size | Approximately 62 MB |
| Output size | Approximately 45 MB |

The automated API test suite also passed all 21 tests, including the five tests added for video resizing.

### Conclusion

The `/video/resize` endpoint was successfully implemented and verified. The test confirmed that FastAPI communicates correctly with the separate FFmpeg container and returns a valid MP4 video with the requested resolution.

---

## Exercise 3 – Video Chroma Subsampling

This exercise implements an endpoint to change the chroma subsampling of an uploaded video using FFmpeg.

### Implemented endpoint

`POST /video/chroma?subsampling=<format>`

**Input:**
- `file`: Uploaded video.
- `subsampling`: Requested chroma format (`444`, `422` or `420`).

**Output:**

An MP4 video encoded using the requested chroma subsampling format.

The implementation uses H.264 encoding and copies the original audio stream.

### Supported formats

| Chroma subsampling | FFmpeg pixel format |
|---|---|
| 4:4:4 | `yuv444p` |
| 4:2:2 | `yuv422p` |
| 4:2:0 | `yuv420p` |

### Testing

The endpoint was tested using the Big Buck Bunny video through the Docker services.

All three conversions completed successfully. FFprobe was used to verify the resulting pixel formats, codec and resolution.

### Experimental results

The following file sizes were measured:

| Chroma subsampling | Pixel format | File size |
|---|---|---:|
| 4:2:0 | `yuv420p` | 25,794,144 bytes |
| 4:2:2 | `yuv422p` | 27,157,336 bytes |
| 4:4:4 | `yuv444p` | 25,754,577 bytes |

The 4:2:2 output produced the largest file in this experiment. The 4:4:4 output was slightly smaller than the 4:2:0 output.

These results were obtained using the same source video and H.264 encoding settings. Compressed file sizes do not necessarily follow the expected ordering of uncompressed chroma data sizes, since encoding and compression also influence the final result.

### Automated tests

Five API tests were added to cover:
- Successful chroma conversion.
- Support for all three formats.
- Rejection of unsupported formats.
- Empty video uploads.
- Oversized video uploads.

The complete test suite passed **59 tests**.

### Conclusion

The `/video/chroma` endpoint was successfully implemented and tested. All three chroma formats were generated and verified using FFprobe, and their resulting file sizes were measured for comparison.

---

## Exercise 4 – Video Information with FFprobe

This exercise implements an endpoint to extract technical metadata from an uploaded video using FFprobe.

### Implemented endpoint

`POST /video/info`

**Input:**
- `file`: Uploaded video (MP4).

**Output:**

A JSON response containing eight metadata fields:

| Field | Description |
|---|---|
| `codec` | Video codec |
| `profile` | Codec profile |
| `width` | Video width in pixels |
| `height` | Video height in pixels |
| `bitrate` | Bitrate in bits per second |
| `frame_rate` | Average frame rate |
| `pixel_format` | Video pixel format |
| `duration` | Video duration in seconds |

### Implementation

The FastAPI service receives the uploaded video and forwards it to the FFmpeg service.

The FFmpeg service temporarily stores the file and executes `ffprobe` with JSON output. It extracts the first video stream's metadata and returns the result to FastAPI.

The endpoint also validates empty uploads and enforces the 100 MB upload limit.

### Experimental results

The endpoint was tested using the original Big Buck Bunny video.

| Metadata | Result |
|---|---|
| Codec | H.264 |
| Profile | Constrained Baseline |
| Resolution | 320 × 180 |
| Bitrate | 702,655 bit/s |
| Frame rate | 24 fps |
| Pixel format | yuv420p |
| Duration | 596.458333 seconds |

### Automated tests and verification

Four API tests were added to cover:
- Successful metadata extraction.
- Empty video uploads.
- Oversized video uploads.
- Errors returned by the FFmpeg service.

The endpoint was tested through Docker using the actual Big Buck Bunny video. FFprobe returned the expected metadata as JSON.

The complete project test suite passed: **63 tests**.

### Conclusion

The `/video/info` endpoint was successfully implemented using FFprobe and integrated into the existing FastAPI and FFmpeg architecture.

---

## Exercise 5 – Video Container with Multiple Audio Tracks

This exercise implements an endpoint to create a 20-second MP4 video containing three different audio tracks.

### Implemented endpoint

`POST /video/container`

**Input:**
- `file`: Uploaded video (MP4).

**Output:**

A single MP4 file (`bbb_20s.mp4`) containing one video stream and three audio streams.

| Stream | Codec | Channels | Bitrate |
|---|---|---|---|
| Video | H.264 | — | 175 kbps |
| Audio 1 | AAC | Mono | 96 kbps |
| Audio 2 | MP3 | Stereo | 96 kbps |
| Audio 3 | AC3 | Stereo | 192 kbps |

### Implementation

The FastAPI service receives the uploaded video and forwards it to the FFmpeg service.

The FFmpeg service uses FFmpeg to:
- Cut the video to 20 seconds.
- Encode the video using H.264.
- Generate an AAC mono audio track.
- Generate an MP3 stereo audio track at a lower bitrate.
- Generate an AC3 stereo audio track.
- Package all four streams into a single MP4 container.

The endpoint validates empty uploads and enforces the 100 MB upload limit.

### Experimental results

The endpoint was tested using the original Big Buck Bunny video.

The resulting file, `bbb_20s.mp4`, was inspected using FFprobe.

| Property | Result |
|---|---|
| Duration | 20.016 seconds |
| Number of streams | 4 |
| Video codec | H.264 |
| AAC audio | Mono, 96 kbps |
| MP3 audio | Stereo, 96 kbps |
| AC3 audio | Stereo, 192 kbps |

### Automated tests and verification

Four API tests were added to cover:
- Successful video container creation.
- Empty video uploads.
- Oversized video uploads.
- Errors returned by the FFmpeg service.

The endpoint was tested through Docker using the actual Big Buck Bunny video. FFprobe confirmed the presence of all four streams with the expected codecs, channel configurations and bitrates.

The complete project test suite passed: **67 tests**.

### Conclusion

The `/video/container` endpoint was successfully implemented using FFmpeg. The final MP4 contains one H.264 video stream and three audio streams encoded in AAC, MP3 and AC3.

---

## Exercise 6 – Track Counter

This exercise implements an endpoint to count the tracks of an uploaded MP4 video and identify their types and codecs using FFprobe.

### Implemented endpoint

`POST /video/tracks`

**Input:**
- `file`: Uploaded video (MP4).

**Output:**

A JSON response containing the total number of tracks (`track_count`) and a list of tracks (`tracks`) with their stream index, type and codec.

### Implementation

The FastAPI service validates the uploaded video and forwards it to the FFmpeg service.

The FFmpeg service temporarily stores the file and executes `ffprobe` to extract information about all streams without re-encoding the video.

The endpoint rejects empty uploads and enforces the 100 MB upload limit.

### Experimental results

The endpoint was tested using the 20-second Big Buck Bunny video generated in Exercise 5.

```bash
curl -f -sS -X POST "http://localhost:8000/video/tracks" \
  -F "file=@videos/bbb_20s.mp4"
```

The endpoint returned four tracks:

| Index | Stream type | Codec |
|---|---|---|
| 0 | Video | H.264 |
| 1 | Audio | AAC |
| 2 | Audio | MP3 |
| 3 | Audio | AC3 |

The JSON response is saved in [evidence/s2-ex6-tracks.json](evidence/s2-ex6-tracks.json).

### Automated tests and verification

Four API tests were added to cover:
- Successful track detection.
- Empty video uploads.
- Oversized video uploads.
- Errors returned by the FFmpeg service.

The complete project test suite was executed inside Docker:

```bash
docker compose run --rm api pytest -v
```

The complete project test suite passed: **71 tests in 0.91 seconds**.

### Conclusion

The `/video/tracks` endpoint was successfully implemented and verified using the actual Big Buck Bunny video. All four expected streams were detected with their corresponding types and codecs.


---

## Exercise 7 – Macroblocks and Motion Vectors

This exercise implements an endpoint to visualize the block structure and motion vectors of a video using FFmpeg.

### Implemented endpoint

`POST /video/motion`

**Input:**
- `file`: Uploaded video (MP4).

**Output:**

An H.264 MP4 video with block boundaries and motion vectors overlaid on the original frames, without audio.

### Implementation

FastAPI forwards the uploaded video to the FFmpeg service. FFmpeg exports motion vectors and video encoding parameters during decoding and uses the `codecview` filter with `mv=pf+bf+bb:block=1` to visualize the available block partitions and motion vectors.

The endpoint validates empty uploads and enforces the existing video upload limit.

### Testing

The endpoint was tested using the 20-second Big Buck Bunny video generated in Exercise 5:

```bash
curl -f -sS -X POST "http://localhost:8000/video/motion" \
  -F "file=@videos/bbb_20s.mp4" \
  --output videos/bbb_motion_api.mp4
```

### Experimental results

The output video showed a rectangular block grid and motion-vector arrows around the moving bird. Static regions generally showed shorter vectors or dots. The result was visually consistent with the video generated by executing FFmpeg directly.

![Block boundaries and motion vectors in the API output](evidence/s2-ex7-motion.png)

The first AI-proposed visualization command worked in this experiment. Its options and visual verification are documented in [PROMPTS.md](PROMPTS.md). The output MP4 is kept locally and can be regenerated with the command above.

### Automated tests and verification

Four API tests were added to cover:
- Successful visualization.
- Empty video uploads.
- Oversized video uploads.
- Errors returned by the FFmpeg service.

The complete project test suite passed: **75 tests in 0.91 seconds**.

### Conclusion

The `/video/motion` endpoint was successfully implemented and verified using Docker and the actual Big Buck Bunny video. Both the block boundaries and motion vectors were visible in the generated output.


---

## Exercise 8 – YUV Histogram

This exercise implements an endpoint that generates a video showing the distribution of Y, U and V values for each frame using FFmpeg.

### Implemented endpoint

`POST /video/histogram`

**Input:**
- `file`: Uploaded video (MP4).

**Output:**

An H.264 MP4 video containing three stacked histograms, without audio.

### Implementation

FastAPI forwards the uploaded video to the FFmpeg service. The service selects the first video stream, converts it to `yuv444p` and applies the `histogram` filter with `display_mode=stack:components=7:levels_mode=linear`. The result is encoded using H.264 and `yuv420p` for playback compatibility.

The endpoint rejects empty uploads and enforces the existing 100 MB video upload limit.

### Testing

The endpoint was tested with the 20-second Big Buck Bunny video from Exercise 5:

```bash
curl -f -sS -X POST "http://localhost:8000/video/histogram" \
  -F "file=@videos/bbb_20s.mp4" \
  --output videos/bbb_histogram_api.mp4
```

### Experimental results

The output displayed three separate histograms: Y (luminance), U (blue-difference chrominance) and V (red-difference chrominance). The distributions change with the contents of the video. The API output was visually consistent with the video generated directly using FFmpeg.

![YUV histogram generated through the API](evidence/s2-ex8-histogram.png)

The generated MP4 remains local and can be regenerated with the command above.

### Automated tests and verification

Four API tests were added to cover:
- Successful histogram generation.
- Empty video uploads.
- Oversized video uploads.
- Errors returned by the FFmpeg service.

The complete project test suite passed: **79 tests in 1.01 seconds**.

### Conclusion

The `/video/histogram` endpoint was successfully implemented and verified using Docker, automated tests and the actual Big Buck Bunny video. All three YUV components were visible in the output.

---

## Exercise 9 – GOP Explorer

This exercise implements an endpoint for inspecting the frame type sequence and encoded frame sizes of a video.

### Implemented endpoint

`POST /video/gop`

**Input:**
- `file`: Uploaded video (MP4).

**Output:**

A JSON response containing `frame_count`, `frame_counts`, `file_size_bytes` and `frames`. Each frame entry contains its zero-based `index`, `type` and encoded `size_bytes`.

### Implementation

FastAPI forwards the uploaded video to the FFmpeg service. FFprobe selects the first video stream and extracts `pict_type` and `pkt_size` using `-show_frames` and JSON output. The service returns the frames in display order and counts the frame types. The upload validation follows the previous video endpoints.

### Testing

Two H.264 versions of the 20-second Big Buck Bunny video were encoded with different GOP and B-frame settings. Both commands disabled scene-cut detection and excluded audio.

```bash
docker compose cp videos/bbb_20s.mp4 ffmpeg:/tmp/bbb_20s.mp4

docker compose exec ffmpeg ffmpeg -y \
  -i /tmp/bbb_20s.mp4 \
  -c:v libx264 -g 12 -bf 0 -sc_threshold 0 -an \
  /tmp/bbb_gop12_bf0.mp4

docker compose exec ffmpeg ffmpeg -y \
  -i /tmp/bbb_20s.mp4 \
  -c:v libx264 -g 48 -bf 2 -sc_threshold 0 -an \
  /tmp/bbb_gop48_bf2.mp4

docker compose cp ffmpeg:/tmp/bbb_gop12_bf0.mp4 videos/bbb_gop12_bf0.mp4
docker compose cp ffmpeg:/tmp/bbb_gop48_bf2.mp4 videos/bbb_gop48_bf2.mp4
```

The API was tested with both encoded videos:

```bash
curl -f -sS -X POST "http://localhost:8000/video/gop" \
  -F "file=@videos/bbb_gop12_bf0.mp4" \
  -o evidence/s2-ex9-gop12-bf0.json

curl -f -sS -X POST "http://localhost:8000/video/gop" \
  -F "file=@videos/bbb_gop48_bf2.mp4" \
  -o evidence/s2-ex9-gop48-bf2.json
```

### Experimental results

| Parameter | Video A | Video B |
|---|---:|---:|
| GOP size (`-g`) | 12 | 48 |
| Maximum B-frames (`-bf`) | 0 | 2 |
| Total frames | 480 | 480 |
| I-frames | 40 | 10 |
| P-frames | 440 | 236 |
| B-frames | 0 | 234 |
| File size (bytes) | 694922 | 470049 |

The complete per-frame results are available in the following JSON files:

- [Video A: GOP 12, B-frames 0](evidence/s2-ex9-gop12-bf0.json)
- [Video B: GOP 48, B-frames 2](evidence/s2-ex9-gop48-bf2.json)

### Automated tests and verification

Four API tests were added for successful GOP extraction, empty uploads, oversized uploads and FFmpeg service errors. A fresh Docker run with `docker compose exec -T api pytest -q -p no:cacheprovider` passed **83 tests in 1.15 seconds**. Both live API responses matched the saved JSON evidence.

### Interpretation (written by the student, without AI)

Both videos had 480 frames. The first video used a GOP size of 12 and no B-frames. It had 40 I-frames and was about 695 KB. The second video used a GOP size of 48 and allowed up to two B-frames in a row. It had 10 I-frames and 234 B-frames, and it was about 470 KB. The second video was about 32% smaller. Since both settings changed at the same time, this test only shows the effect of using them together.

---

## Exercise 10 – Prompt Battle

Codex and Claude Sonnet 5.5 Medium implemented `POST /video/tracks` using the same prompt and Exercise 5 baseline (`4297a2e`). Claude also saw the earlier Codex progress summary. Both original implementations were tested in isolated Docker containers with the same 71 tests and the same 20-second Big Buck Bunny MP4. [Prompt and agent log](PROMPTS.md#exercise-10--prompt-battle)

| Metric | Codex | Claude Sonnet 5.5 Medium |
|---|---:|---:|
| Live API | HTTP 200, four correct tracks | HTTP 200, four correct tracks |
| Tests passing | 71/71 | 71/71 |
| Added production lines | 65 | 102 |
| Time spent fixing candidate code | 0 minutes | 0 minutes |

The line counts include nonblank, non-comment additions in `app/main.py` and `ffmpeg/server.py`. A final newline on an existing line does not count as a code addition. Both responses listed H.264 video followed by AAC, MP3 and AC3 audio. [Docker test output](evidence/s2-ex10-tests.txt) · [Matching JSON response](evidence/s2-ex10-tracks.json)

**Verdict.** Both worked on the first implementation. Codex used 37 fewer production lines and set a timeout on FFprobe. Claude extracted stream parsing into a separate function, which makes the parsing easier to test independently. For this endpoint, Codex was the better fit on code size and timeout handling. The existing project endpoint remains in place.

## P2 – Codec Wars and the Monster API

See the [P2 lab report](P2.md) for API usage, benchmark evidence, and Studio instructions.
