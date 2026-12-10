# AI Usage – P1

AI was used as a guide throughout the implementation of the exercises, helping to understand the concepts involved, implement the required files, execute commands and troubleshoot errors.

The prompts below summarize the main requests made during the process.

## Exercise 1 – FastAPI and Docker

### Understanding and implementing the application

- Asked AI to guide me through the implementation of the exercise step by step, following the lab instructions.
- Asked for explanations of the required files, application structure and how to implement the FastAPI application.
- Asked for help understanding the concepts of APIs, endpoints, FastAPI and Uvicorn.

### Running and testing the application

- Asked AI how to run the FastAPI application locally using Uvicorn.
- Asked for help troubleshooting errors encountered while running the application.
- Asked how to verify that the `/health` endpoint worked correctly and how to access the Swagger documentation at `/docs`.

### Docker containerization

- Asked AI for guidance on creating the Dockerfile to containerize the FastAPI application.
- Asked for help understanding and executing the Docker build and run commands.
- Asked how to test the application running inside the Docker container.

### Manual corrections and troubleshooting

- Created and configured the Python virtual environment and installed the required dependencies.
- Corrected the application configuration to ensure that the FastAPI instance (`app`) was properly defined and accessible to Uvicorn.
- Used the correct Uvicorn command to launch the application.
- Understood that accessing `/` returned a `404 Not Found` because no root endpoint was defined; the implemented endpoint was `/health`.
- Created the Dockerfile using `python:3.12-slim`, configured the working directory, copied the required files, installed dependencies and configured Uvicorn to listen on `0.0.0.0:8000`.
- Built the Docker image (`jpeg-api`) and ran the container with port mapping `8000:8000`.
- Verified that the application worked inside the container by accessing `/health` and `/docs`.

---

## Exercise 2 – FFmpeg Docker Container

### Implementation and testing

- Asked AI to guide me through the implementation of the FFmpeg Docker exercise.
- Asked for explanations of what Docker images and containers are and how they relate to running software such as FFmpeg.
- Asked for guidance on creating a dedicated Dockerfile for FFmpeg.
- Asked for help understanding the Docker build and run commands used to create and test the container.
- Asked how to verify that FFmpeg was correctly installed and running inside the container.

### Manual corrections and verification

- Created a dedicated `ffmpeg/` directory and Dockerfile.
- Used `linuxserver/ffmpeg:latest` as the base image.
- Built the Docker image named `ffmpeg-container`.
- Executed FFmpeg inside the container using `docker run ffmpeg-container -version`.
- Verified that FFmpeg returned its version and build configuration and exited successfully with code 0.

The implementation and testing were verified manually through the terminal.

---

## Exercise 3 – Migration of S1

### Implementation

- Asked AI to inspect the existing S1 project and propose a modular structure for migrating its processing code into P1.
- Asked AI to help separate the reusable processing classes into individual modules under `services/`.
- Asked AI to organize the API separately under `app/`.
- Asked AI to help migrate and adapt the original tests to the new modular structure.
- Asked AI to help complete the migration of the remaining processing functions, including wavelet image saving and FFmpeg encoding and metric calculations.

### Manual corrections and verification

- Created the new `app/`, `services/` and `tests/` directories.
- Separated `ColorTranslator`, `JPEGBlock`, `RLE` and `WaveletCodec` into individual modules.
- Created a module combining the Mini-JPEG processing pipeline, PSNR calculation, wavelet image saving and FFmpeg-related functions.
- Adapted the tests to import and verify the functionality from the new modular structure.
- Reviewed the proposed module structure and created and organized the files manually.
- Verified the imports and module organization.
- Installed the required dependencies and ran the tests using pytest.
- Checked the test results and verified that all 33 tests passed.

---

## Exercise 4 – Four API Endpoints

### Implementation and debugging
- We had to change AI chats because the last one was working really bad so i sended a summary and the zip again and we continued exercise 4 which was mostly completed but it was not done correctly.
- Asked AI to review the existing FastAPI application and identify problems affecting the four endpoints required by Exercise 4.
- Asked AI to check the endpoint registrations and the relationship between the route functions and the existing processing functions.
- Asked AI to provide an adjusted version of `main.py` while retaining the existing Mini-JPEG processing code.
- Asked AI to help correct the image resizing and chroma subsampling endpoints and centralize image loading and validation.

### Manual verification

- Tested `POST /color/rgb-to-yuv` through `/docs`.
- Uploaded an image and tested `POST /image/resize` through `/docs`.
- Uploaded an image and tested `POST /image/chroma` through `/docs`.
- Uploaded an image and tested `POST /jpeg/encode` through `/docs`.
- Captured screenshots of the endpoint responses to document the verification.

### Corrections and observations

- Identified that the image-loading function had been registered as the endpoint for both image resizing and chroma subsampling instead of the corresponding processing functions.
- Corrected the endpoint structure so the image-loading logic is used as a shared helper rather than as an endpoint.
- Reviewed the image validation and error-handling logic.
- Clarified that the Mini-JPEG endpoint reports raw image-array sizes and RLE-related metrics, rather than the size of a standard JPEG file.

### Automated Testing and Debugging

- Asked AI for guidance on implementing automated tests for the four API endpoints using `pytest` and FastAPI's `TestClient`.
- Asked AI to help structure the tests to verify both successful endpoint responses and invalid input handling.
- Asked AI to help resolve Python import errors during test collection by configuring the project root in `tests/conftest.py`.
- Asked AI to help debug numerical assertion mismatches in the RGB-to-YUV test by comparing the expected values with the values returned by the existing implementation.
- Asked AI to review the test results and identify the remaining corrections needed to achieve a successful test run.

### Verification

- Executed the automated API tests using `python3 -m pytest tests/test_api.py -v`.
- Verified that all 10 tests passed successfully.

---

## Exercise 5 – Docker Compose

### Implementation

- Asked AI to help choose a communication method between the FastAPI and FFmpeg containers, comparing HTTP communication with a shared volume.
- Asked AI to help structure a separate FFmpeg container with a lightweight HTTP server.
- Asked AI to help configure Docker Compose to launch both services and establish communication between them.
- Asked AI to help implement an API endpoint that forwards an HTTP request to the FFmpeg service.

### Testing and verification

- Built and launched both services using `docker compose up --build`.
- Checked that both containers were running using `docker compose ps`.
- Tested communication between the API and FFmpeg containers using `curl http://localhost:8000/ffmpeg/health`.
- Verified that the FFmpeg container executed FFmpeg and returned its version information through the API.
- Captured screenshots documenting the Docker Compose setup and inter-container communication.

---

## Exercise 6 – JPEG vs JPEG2000 as a Service

### Understanding and implementation

- Asked AI to guide the implementation of Exercise 6, adapting the JPEG vs JPEG2000 comparison from Seminar 1 (Exercise 9) into a FastAPI service.
- Asked for explanations of how the API container and FFmpeg container communicate through Docker Compose.
- Asked how to configure and use the `FFMPEG_URL` environment variable.
- Asked for help implementing the JPEG and JPEG2000 encoding search, selecting the candidate closest to a user-provided target file size.
- Asked for explanations of the PSNR and SSIM calculations and how to return the results as JSON.

### Testing and troubleshooting

- Asked AI how to verify that the FFmpeg service was running and accessible from the API container.
- Asked for help troubleshooting Docker Compose commands and container communication.
- Asked how to test the FFmpeg `/battle` endpoint independently using Python's `urllib` module.
- Asked how to inspect the available JPEG2000 encoder options in FFmpeg.
- Asked whether the JPEG2000 quality parameter could be controlled using FFmpeg's `-q:v` option.
- Asked for help inspecting the encoding sizes for each tested quality setting through Docker logs.
- Asked how to integrate the FFmpeg functionality into the public FastAPI `/battle` endpoint.
- Asked for help testing the completed endpoint through Swagger UI and `curl`.

### Manual corrections and verification

- Configured the FFmpeg service in `docker-compose.yml`, exposing it internally on port 8001 and configuring the API to use `http://ffmpeg:8001`.
- Corrected the working-directory issue when running Docker Compose commands from outside the `P1` directory.
- Verified that the API container could communicate with the FFmpeg container through its internal Docker network.
- Inspected the available JPEG2000 encoder options using `ffmpeg -h encoder=jpeg2000`.
- Preserved the original JPEG2000 quality values from the S1 experiment: 50, 60, 70, 80, 90 and 100.
- Added debugging output to inspect the file sizes produced by each quality setting. Used `flush=True` so the Python output appeared immediately in the Docker logs.
- Observed that the tested quality ranges did not produce files as small as the requested 50,000 bytes.
- Implemented the FastAPI `/battle` endpoint, reusing the existing image-loading validation function and forwarding the original uploaded image bytes to FFmpeg.
- Added error handling for communication failures and invalid responses from the FFmpeg service.
- Tested the endpoint through Swagger UI and `curl`, receiving HTTP `200 OK`.
- Added fields to the JSON response to report the difference between the requested and resulting file sizes and whether the target was reached.

### Verified test results

Test image: `images/test.JPG`

Resolution: 2592 × 3888 pixels

Target file size: 50,000 bytes

Observed results:

- **JPEG:** 228,808 bytes, quality 31, PSNR 35.047328, SSIM 0.88024. The target was not reached.
- **JPEG2000:** 91,291 bytes, quality 100, PSNR 34.391857, SSIM 0.881329. The target was not reached.

The endpoint successfully returned both results in JSON format with HTTP `200 OK`.

The main limitation identified was that the tested encoding quality ranges did not include settings capable of reaching the requested target size for this particular image.

---

## Exercise 7 – Automated Testing and Code Coverage

### Test generation and implementation

- Asked AI to review the existing automated API tests and identify endpoints and behaviours that were not yet covered.
- Asked AI to generate additional tests for the `/battle` endpoint using FastAPI's `TestClient`.
- Asked AI to help test successful requests, invalid image uploads, invalid target sizes and errors returned by the FFmpeg service.
- Asked AI to explain how to mock the FFmpeg HTTP request using `monkeypatch`, allowing the API tests to run without performing actual image compression.
- Asked AI to help configure and execute `pytest-cov` to measure the project's code coverage.

### Testing and troubleshooting

- Executed the API tests inside Docker using `docker compose run --rm api pytest tests/test_api.py -v`.
- Initially, Docker continued to collect only the original 10 API tests, even though the six new tests had been added locally.
- Asked AI to help investigate the discrepancy between the local test file and the version available inside the container.
- Inspected the Docker Compose configuration and checked whether the new test functions were present inside the container.
- Identified that the API image contained an older copy of the project files.
- Rebuilt the API image using `docker compose build --no-cache api`.
- Verified that the six new test functions were then available inside Docker.

### Verification

- Ran the API test suite and verified that all 16 API tests passed.
- Executed the complete test suite inside Docker using `pytest-cov`.
- Verified that all 49 tests passed successfully.
- Measured the final total code coverage at 94%, exceeding the required 70%.
- Captured the terminal output showing the test results and coverage report in `images/tests2.png`.

---

### AI-generated test validation

The generated tests were reviewed and adapted to the actual API implementation before execution. No specific incorrect AI-generated test requiring a separate correction was encountered during this exercise.

## Exercise 8 – README and Architecture

### Architecture diagram

- Asked AI to analyse the project structure and generate a Mermaid architecture diagram representing the actual application.
- Asked AI to identify the main components, including the FastAPI application, processing services, FFmpeg container and communication between both containers.
- Asked AI to explain the data flow between the API and FFmpeg services.
- Reviewed the generated diagram against the actual implementation, including `app/main.py`, the `services/` modules, `ffmpeg/server.py` and `docker-compose.yml`.
- Saved the final architecture diagram as `images/architecture.png`.

### README documentation

- Asked AI to help structure and improve the README so that someone unfamiliar with the project could understand and run the application.
- Asked AI to generate a project overview explaining the purpose of the application and its main components.
- Asked AI to document the project directory structure and explain how to build, start and stop the Docker services.
- Asked AI to prepare `curl` examples for all API endpoints, including the required parameters and image uploads.
- Reviewed the generated documentation against the actual FastAPI implementation to ensure that the endpoint paths, HTTP methods and parameters were correct.
- Added the architecture diagram and the Exercise 8 documentation to the README while preserving the previous exercise sections.

### Manual verification

- Started the application from scratch using `docker compose up --build -d`.
- Verified that both containers were running using `docker compose ps`.
- Tested both health endpoints and confirmed communication between the API and FFmpeg containers.
- Executed the documented `curl` examples for all seven endpoints.
- Verified that image resizing and chroma subsampling generated the expected output files.
- Verified that the Mini-JPEG endpoint returned its encoding metrics.
- Verified that the JPEG vs JPEG2000 endpoint returned the compression results, including file sizes, PSNR and SSIM.
- Confirmed that all endpoints worked successfully with the documented commands.

---

## Exercise 9 – AI Review of Infrastructure

### Infrastructure review

- Asked AI to review the API Dockerfile, FFmpeg Dockerfile and Docker Compose configuration.
- Asked AI to identify possible improvements related to image size, container security, layer caching, secrets management and service reliability.
- Asked AI to evaluate the suggestions and explain their advantages and disadvantages.
- Reviewed the recommendations and decided which changes were appropriate for the project.

### Implemented improvements

- Modified the API Dockerfile to create and use a dedicated non-root user.
- Added `PYTHONDONTWRITEBYTECODE` and `PYTHONUNBUFFERED` environment variables.
- Modified the FFmpeg Dockerfile to install packages using `--no-install-recommends`.
- Created a non-root user for the FFmpeg container.
- Added a health check to the FFmpeg service in Docker Compose.
- Updated the API service dependency to wait until FFmpeg reports a healthy status.

### Rejected suggestions

- Considered switching to Alpine-based images but rejected the suggestion due to potential compatibility issues with Python dependencies.
- Considered removing tests from the API image but rejected it because the assignment requires executing pytest inside Docker.
- Considered using multi-stage builds but decided they were unnecessary because the current Dockerfiles do not require a separate compilation stage.

### Verification and results

- Recorded the original Docker image sizes using `docker images`.
- Rebuilt both images using `docker compose build --no-cache`.
- Verified that both containers run using non-root users.
- Verified that the FFmpeg health check works and that the API starts after FFmpeg becomes healthy.
- Executed the complete test suite inside Docker and confirmed that all 49 tests passed.
- Confirmed that code coverage remained at 94%.
- Compared the image sizes before and after the improvements.

The combined image content size decreased from 405 MB to 338 MB, representing an approximately 16.5% reduction.

## Exercise 10 – AI as Attacker

### Prompts used

**1. Identifying potential attacks**

AI was asked to review the FastAPI implementation and identify ways an attacker could break the API. The analysis focused on uploaded files, image validation, filename handling, resource consumption and concurrent requests.

**2. Testing the attacks**

The suggested attacks were tested against the running Docker containers. These included:
- Uploading corrupt image files.
- Uploading files with path traversal filenames.
- Uploading oversized files.
- Uploading images exceeding the configured pixel limit.
- Sending 100 simultaneous requests to the resize endpoint.

**3. Analysing and fixing the vulnerability**

After identifying that the application had no explicit upload-size limit, AI was used to help implement a 10 MB limit in the shared image-loading function. The implementation was then tested manually with normal, oversized and large valid images.

### Manual work and verification

All suggested attacks were executed against the actual API rather than assumed to be vulnerabilities.

The upload-size validation was implemented and verified manually. The complete regression test suite was also executed inside Docker after the change.

Final results:
- 49 tests passed.
- 94% total code coverage.
- The fix was committed as `46c9186`.

The attack results and implementation details are documented in `AI_ATTACKS.md`.


# AI USAGE - S2 

## Exercise 1 – AI Context Comparison

### Objective

Evaluate whether providing an AI coding agent with an `AI_CONTEXT.md` file improves its understanding of an existing project and the quality of its implementation.

### Experimental setup

The same task was given to two separate ChatGPT conversations:

- **Experiment A – Without context:** The agent received the project files but was not given `AI_CONTEXT.md`.
- **Experiment B – With context:** The agent received the project files and the `AI_CONTEXT.md` instructions.

Both agents were asked to implement a video metadata endpoint using FastAPI and FFprobe, inspect the existing architecture, add tests and explain their changes.

### Results

**Experiment A – Without context**
- Implemented `POST /video/metadata`.
- Added FFprobe communication through the separate FFmpeg service.
- Reported 56 passing tests, with 3 existing wavelet-related tests excluded.
- Reported a successful real FFprobe integration test.
- Modified 7 files.
- Proposed changing the FFmpeg server startup behavior to make it easier to test independently.
- Reported correcting `httpx2` to `httpx`.

**Experiment B – With context**
- Implemented `POST /video/metadata`.
- Followed the documented FastAPI and FFmpeg service architecture.
- Introduced a separate `ffmpeg/metadata.py` module for metadata extraction.
- Reported 25 passing focused tests.
- Reported a successful real FFprobe integration test.
- Modified 9 files.
- Did not introduce additional Python dependencies.
- Explicitly considered Docker configuration and existing project conventions.

### Limitations

Neither agent could run the complete original test suite because PyWavelets was unavailable and package installation was blocked by network restrictions.

The reported test results are therefore not directly comparable: the agents reported different test scopes.

The actual implementations still need to be inspected before their correctness and maintainability can be evaluated.

### Preliminary conclusion

Providing `AI_CONTEXT.md` appeared to improve the agent's awareness of the project's architecture, conventions and testing structure. The context-assisted implementation also separated metadata extraction into a dedicated module.

However, the experiment does not yet demonstrate that the context-assisted implementation is objectively better. Further inspection of the code and verification on the local project are needed before reaching a final conclusion.

### Final code inspection and verdict

After inspecting both generated ZIP files, the context-assisted implementation was judged to be better structured.

The main advantages were:

- Separation of FFprobe metadata extraction into a dedicated Python module.
- Explicit timeout handling for FFprobe.
- Updates to the Dockerfiles to include the new module.
- Dedicated tests for metadata extraction and fallback behaviour.

The implementation without context also followed the existing two-service architecture, but kept more of the metadata logic inside the FFmpeg server.

During inspection, a discrepancy was discovered: the no-context agent claimed to have corrected `httpx2` to `httpx`, but the delivered ZIP still contained `httpx2`. Both ZIPs had this same dependency entry.

The context-assisted version also had an edge case in frame-rate parsing: an invalid but non-empty `avg_frame_rate` value such as `0/0` prevents fallback to `r_frame_rate`.

**Final conclusion:** Providing `AI_CONTEXT.md` helped the AI agent produce a more modular and better-integrated implementation. The experiment suggests that supplying project-specific architecture and coding conventions improves the quality of AI-assisted development. However, the results still require local execution and verification before either implementation can be considered production-ready.


---

## Exercise 2 – Video Resolution

### Objective

Implement a FastAPI endpoint that receives an uploaded video, forwards it to the separate FFmpeg service and returns a version with a user-specified resolution.

### Prompt and implementation guidance

Asked AI to guide the implementation step by step, following the existing FastAPI and FFmpeg service architecture.

The task was to:

- Inspect the existing project structure and relevant source files.
- Implement a `POST /video/resize` endpoint.
- Accept an uploaded video and the requested width and height.
- Forward the video to the FFmpeg service.
- Use FFmpeg to resize the video and return the resulting MP4 file.
- Add appropriate input validation and automated tests.
- Preserve the existing architecture and coding conventions.

### Implementation

The following changes were implemented:

- Added `POST /video/resize` in `app/main.py`.
- Added a `resize_video()` function in `ffmpeg/server.py` to execute the FFmpeg conversion.
- Added a video request handler to the FFmpeg HTTP server.
- Used H.264 encoding for the output video while copying the original audio stream.
- Added validation for video dimensions, even width and height, empty uploads and maximum upload size.
- Configured a separate 100 MB upload limit for video processing, keeping the existing limits for other operations unchanged.

### Testing and troubleshooting

- Created a Python virtual environment to install the project dependencies.
- Added five automated tests covering successful requests and invalid inputs.
- Initially used a 25 MB upload limit, but discovered that the Big Buck Bunny source video was approximately 62 MB.
- Increased the video-specific upload limit to 100 MB in both services.
- Rebuilt and started the Docker services using `docker compose up --build -d`.
- Verified that both containers were running and that the FFmpeg service was healthy.
- Tested the API health endpoint using `curl`.

### Verification results

The API tests were executed using:

```bash
python -m pytest -v tests/test_api.py
```

All **21 tests passed**, including the five new video-resizing tests.

The endpoint was also tested with the actual Big Buck Bunny video using:

```bash
curl -X POST "http://localhost:8000/video/resize?width=640&height=360" \
  -F "file=@videos/big_buck_bunny.mp4" \
  --output videos/big_buck_bunny_640x360.mp4
```

The request completed successfully through the FastAPI and FFmpeg Docker services.

FFprobe confirmed the output properties:

- Original resolution: 320 × 180.
- Output resolution: 640 × 360.
- Video codec: H.264.
- Original file size: approximately 62 MB.
- Output file size: approximately 45 MB.

### Manual work and corrections

- Downloaded Big Buck Bunny and stored it locally in `videos/`.
- Added video files and the virtual environment to `.gitignore`.
- Executed a local FFmpeg command to understand and verify the expected resizing operation.
- Adjusted the upload limits after checking the actual source video size.
- Rebuilt the Docker services and verified the complete API-to-FFmpeg processing pipeline.
- Inspected the resulting MP4 with FFprobe to confirm its codec and resolution.

### Conclusion

The `POST /video/resize` endpoint was successfully implemented and tested. Both the automated API tests and a real Docker integration test confirmed that the application can receive a video, process it through the separate FFmpeg service and return the resized MP4 file.

---

## Exercise 3 – Video Chroma Subsampling

### Objective

Implement an endpoint to change the chroma subsampling of an uploaded video using FFmpeg. The endpoint must support 4:4:4, 4:2:2 and 4:2:0, allowing their resulting file sizes to be compared.

### AI assistance

AI was used to help implement the feature following the existing project architecture and conventions.

The implementation was divided into three parts:

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `change_video_chroma()` to encode the video using the requested pixel format.
   - Added `handle_video_chroma()` to receive and process uploaded videos.
   - Registered the `/video/chroma` route.

2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/chroma`.
   - Added validation for supported formats, empty files and the 100 MB upload limit.
   - Forwarded the video to the FFmpeg service and returned the processed MP4.

3. **Automated tests (`tests/test_api.py`)**
   - Added five tests covering successful conversion, all supported formats, invalid formats, empty uploads and oversized uploads.

### Implementation details

The three supported formats map to these FFmpeg pixel formats:

| Subsampling | Pixel format |
|---|---|
| 4:4:4 | `yuv444p` |
| 4:2:2 | `yuv422p` |
| 4:2:0 | `yuv420p` |

The video is encoded using H.264, while the original audio stream is copied without re-encoding.

### Testing and verification

- All five new API tests passed.
- The complete project test suite passed: **59 tests**.
- Rebuilt and tested both Docker services.
- Processed the Big Buck Bunny video using all three chroma formats.
- Used FFprobe to verify the resulting pixel formats.

### Experimental results

| Subsampling | Output size |
|---|---:|
| 4:2:0 | 25,794,144 bytes |
| 4:2:2 | 27,157,336 bytes |
| 4:4:4 | 25,754,577 bytes |

The 4:2:2 version was the largest, while the 4:4:4 version was slightly smaller than the 4:2:0 version. This demonstrates that compressed output sizes do not necessarily follow the theoretical ordering of raw chroma data sizes.

### Troubleshooting

During integration testing, the FFmpeg route initially returned 404 errors because its route check was placed after the general unknown-route check. Moving the `/video/chroma` dispatch before that check resolved the issue.

### Result

Exercise 3 was successfully implemented, tested and verified using Docker, FFmpeg and FFprobe.

---

## Exercise 4 – Video Information using FFprobe

### Objective

Implement an endpoint that receives an uploaded video and returns its technical metadata using FFprobe.

The endpoint should return at least five relevant fields, including codec, profile, bitrate, frame rate, pixel format and duration.

### AI assistance

AI was used to help implement the feature following the existing FastAPI and FFmpeg service architecture.

The implementation was divided into three parts:

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `get_video_metadata()` to execute FFprobe.
   - Requested metadata in JSON format.
   - Extracted video codec, profile, resolution, bitrate, frame rate, pixel format and duration.
   - Added `handle_video_info()` to receive uploaded videos and return JSON.
   - Registered the `/video/info` route.

2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/info`.
   - Validated empty and oversized uploads.
   - Forwarded the video to the FFmpeg service.
   - Parsed and returned the metadata as JSON.

3. **Automated tests (`tests/test_api.py`)**
   - Added four tests covering successful extraction, empty uploads, oversized uploads and FFmpeg service errors.

### Testing and verification

- All four new API tests passed.
- Docker images were rebuilt successfully.
- Both services started successfully, with the FFmpeg service reporting healthy.
- Tested the endpoint using the actual Big Buck Bunny video.
- Verified that the returned metadata was correct.
- The complete project test suite passed: **63 tests**.

### Experimental results

The original Big Buck Bunny video produced the following metadata:

| Field | Result |
|---|---|
| Codec | h264 |
| Profile | Constrained Baseline |
| Width | 320 |
| Height | 180 |
| Bitrate | 702655 bit/s |
| Frame rate | 24.0 |
| Pixel format | yuv420p |
| Duration | 596.458333 seconds |

### Conclusion

Exercise 4 was successfully implemented and tested. The endpoint returns technical video metadata as JSON using FFprobe, following the existing two-service architecture.

---

## Exercise 5 – Video Container with Multiple Audio Tracks

### Objective

Create a 20-second version of Big Buck Bunny and package one video stream and three audio tracks into a single MP4 container using FFmpeg.

The required audio formats are AAC mono, MP3 stereo with a lower bitrate, and AC3.

### AI assistance

AI was used to help implement the feature following the existing FastAPI and FFmpeg service architecture.

**Prompt used:**

"Implement an endpoint that receives an uploaded video, cuts it to 20 seconds, exports its audio in three formats (AAC mono, MP3 stereo at a lower bitrate, and AC3), and packages the video and all three audio tracks into a single MP4 file using FFmpeg. Follow the existing project architecture and coding conventions. Add appropriate tests."

The implementation was divided into three parts:

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `create_video_container()` to execute FFmpeg.
   - Encoded the video using H.264.
   - Generated an AAC mono audio track at 96 kbps.
   - Generated an MP3 stereo audio track at 96 kbps.
   - Generated an AC3 stereo audio track at 192 kbps.
   - Limited the output duration to 20 seconds.
   - Added `handle_video_container()` to receive uploaded videos and return the resulting MP4.
   - Registered the `/video/container` route.

2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/container`.
   - Validated empty and oversized uploads.
   - Forwarded the video to the FFmpeg service.
   - Returned the generated MP4 file as a response.

3. **Automated tests (`tests/test_api.py`)**
   - Added four tests covering successful container creation, empty uploads, oversized uploads and FFmpeg service errors.

### Testing and verification

- All four new API tests passed.
- The complete project test suite passed: **67 tests**.
- Docker images were rebuilt successfully.
- Both services started successfully, with the FFmpeg service reporting healthy.
- Processed the actual Big Buck Bunny video through the endpoint.
- Used FFprobe to inspect the resulting MP4 and verify all four streams.

### Experimental results

The generated file was `bbb_20s.mp4`.

FFprobe confirmed the following:

| Stream | Codec | Channels | Bitrate |
|---|---|---|---|
| Video | H.264 | — | 175,214 bit/s |
| Audio 1 | AAC | 1 (mono) | 96,287 bit/s |
| Audio 2 | MP3 | 2 (stereo) | 96,004 bit/s |
| Audio 3 | AC3 | 2 (stereo) | 192,000 bit/s |

The final container duration was **20.016 seconds** and contained exactly four streams.

### Conclusion

Exercise 5 was successfully implemented, tested and verified using Docker, FFmpeg and FFprobe. The resulting MP4 contains one H.264 video stream and three audio streams encoded in AAC, MP3 and AC3.

---

## Exercise 6 – Track Counter

### Objective

Implement an endpoint that counts the tracks of an uploaded MP4 and identifies their types and codecs using FFprobe. Test the endpoint using the 20-second Big Buck Bunny video generated in Exercise 5.

### AI assistance

AI was used to help implement the feature following the existing FastAPI and FFmpeg service architecture.

**Prompts used:**

- Asked AI to inspect the existing GitHub repository and provide step-by-step instructions to continue the seminar on a different Mac.
- "thats my actual `server.py`**, give me the entire code with the modifications:**"
- Provided the existing `app/main.py` and `tests/test_api.py` files and requested their complete updated versions through the conversation.
- Provided terminal screenshots to verify the Docker setup, automated tests and real video response.
- Asked AI to help document the exercise following the existing README structure.

The implementation was divided into three parts:

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `get_video_tracks()` to execute FFprobe and extract the index, type and codec of each stream in JSON format.
   - Added `handle_video_tracks()` to process uploaded videos and return the track information.
   - Registered the `/video/tracks` route before the general unknown-route check.

2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/tracks`.
   - Validated empty uploads and enforced the existing 100 MB video upload limit.
   - Forwarded the video to the FFmpeg service and returned the JSON response.
   - Added error handling for failures in communication with the FFmpeg service.

3. **Automated tests (`tests/test_api.py`)**
   - Added four tests covering successful track extraction, empty uploads, oversized uploads and FFmpeg service errors.
   - Used mocked FFmpeg responses to test the API independently of the actual video processing.

### Testing and verification

- Cloned the existing repository and verified that all 67 previous tests passed on the new Mac.
- Created a separate working branch (`s2-ex6`) and integrated the updated Python files.
- Initially ran Docker Compose from the repository root, which returned `no configuration file provided: not found`. Changed to the `P1` directory to resolve the issue.
- Rebuilt both Docker images and verified that both services were running, with the FFmpeg service reporting healthy.
- All four new API tests passed.
- The complete project test suite passed: **71 tests in 0.91 seconds**.

The endpoint was tested with the actual video generated in Exercise 5:

```bash
curl -f -sS -X POST "http://localhost:8000/video/tracks" \
  -F "file=@videos/bbb_20s.mp4"
```

### Experimental results

| Track index | Type | Codec |
|---|---|---|
| 0 | Video | H.264 |
| 1 | Audio | AAC |
| 2 | Audio | MP3 |
| 3 | Audio | AC3 |

The endpoint returned a track count of **4**, matching the streams expected from Exercise 5. The JSON response was saved in [evidence/s2-ex6-tracks.json](evidence/s2-ex6-tracks.json).

### Conclusion

Exercise 6 was successfully implemented and verified using Docker, automated API tests and a real FFprobe request. The endpoint correctly identified all four tracks without re-encoding the uploaded video.


---

## Exercise 7 – Macroblocks and Motion Vectors

### Objective

Implement an endpoint that generates a video showing block boundaries and motion vectors using FFmpeg. Verify the first AI-proposed visualization command rather than assuming it works.

### AI assistance

AI was asked to continue the seminar step by step following the existing project architecture. We provided the output of the FFmpeg filter help and screenshots of the direct FFmpeg output and the API-generated video for verification.

**First AI-proposed visualization command:**

```bash
docker compose exec ffmpeg ffmpeg -y \
  -flags2 +export_mvs \
  -export_side_data +venc_params \
  -i /tmp/bbb_20s.mp4 \
  -vf "codecview=mv=pf+bf+bb:block=1" \
  -c:v libx264 -pix_fmt yuv420p -an \
  /tmp/bbb_motion.mp4
```

Before running it, we checked the supported `codecview` options using `docker compose exec ffmpeg ffmpeg -h filter=codecview` and copied the Exercise 5 video into the container:

```bash
docker compose cp videos/bbb_20s.mp4 ffmpeg:/tmp/bbb_20s.mp4
```

The command requests motion-vector export with `-flags2 +export_mvs` and video encoding parameters with `-export_side_data +venc_params`. The `codecview` filter displays forward and backward prediction vectors where available and the block partition structure. The output is encoded as H.264 without audio.

### Implementation

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `visualize_video_motion()` to execute the verified FFmpeg command.
   - Added `handle_video_motion()` and registered `/video/motion`.

2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/motion`.
   - Validated empty and oversized uploads.
   - Forwarded the video to the FFmpeg service and returned the generated MP4.

3. **Automated tests (`tests/test_api.py`)**
   - Added four tests covering successful requests, empty uploads, oversized uploads and FFmpeg service errors.
   - Mocked the FFmpeg response to test the API independently of the actual visualization.

### Testing and verification

- Created a working branch (`s2-ex7`) based on Exercise 6.
- Verified that FFmpeg 7.1.6 supports the required `codecview` options.
- Executed the first proposed command and opened the resulting video in QuickTime Player.
- Integrated the AI-generated Python files and rebuilt the Docker services.
- Executed `docker compose run --rm api pytest -v`: **75 tests passed in 0.91 seconds**.
- Tested the new endpoint using the real Big Buck Bunny video:

```bash
curl -f -sS -X POST "http://localhost:8000/video/motion" \
  -F "file=@videos/bbb_20s.mp4" \
  --output videos/bbb_motion_api.mp4
```

### Experimental results and AI command review

Both the direct FFmpeg output and the API-generated output displayed the block grid and motion vectors, especially around the moving bird. No error was observed with the first proposed visualization command for this input and FFmpeg version, so no command correction was necessary.

The two outputs were compared visually; no pixel-by-pixel comparison was performed. The visualization depends on the information exported by the decoder, and the arrows represent motion predictions rather than direct measurements of physical motion.

The screenshot is stored in [evidence/s2-ex7-motion.png](evidence/s2-ex7-motion.png). The generated videos remain local and are not intended to be committed to GitHub.

### Conclusion

Exercise 7 was successfully implemented and verified using automated tests and a real Docker integration test. The first AI-generated visualization command was checked against the installed FFmpeg version and confirmed visually before being integrated into the API.


---

## Exercise 8 – YUV Histogram

### Objective

Implement an endpoint that outputs a video showing the YUV histogram using the FFmpeg `histogram` filter.

### AI assistance

We continued the step-by-step ChatGPT workflow established in Exercises 6 and 7. The AI was given the existing project architecture and the previously working implementation as context. We first tested the proposed FFmpeg filter directly and then integrated it into the API.

**AI-proposed FFmpeg command:**

```bash
docker compose cp videos/bbb_20s.mp4 ffmpeg:/tmp/bbb_20s.mp4
docker compose exec ffmpeg ffmpeg -y \
  -i /tmp/bbb_20s.mp4 \
  -vf "format=yuv444p,histogram=display_mode=stack:components=7:levels_mode=linear" \
  -c:v libx264 -pix_fmt yuv420p -an \
  /tmp/bbb_histogram.mp4
```

The AI chose stacked histograms, all three components (`components=7`) and linear scaling. The command converts the input to YUV 4:4:4 before computing the histograms and produces an H.264 MP4 without audio. Reference: [FFmpeg histogram filter documentation](https://ffmpeg.org/ffmpeg-filters.html#histogram).

We supplied a screenshot of the resulting histogram video to the AI before replacing the Python files. The following user prompts were also part of the development and verification process:

- "okay sorry i left it yd and now i dont remember where we left it, remind me what i have to do please"
- "75 passed"
- "yes, now all 79 passed"
- "thats what i have, the one from yd and now's"

### Implementation

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `generate_video_histogram()` to run the verified filter with explicit selection of the first video stream (`-map 0:v:0`).
   - Added `handle_video_histogram()` and registered `/video/histogram`.

2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/histogram`.
   - Validated empty and oversized uploads.
   - Forwarded the video to the FFmpeg service and returned the generated MP4.

3. **Automated tests (`tests/test_api.py`)**
   - Added four tests covering successful requests, empty uploads, oversized uploads and FFmpeg service errors.
   - Mocked the FFmpeg response to test the API independently of the actual video processing.

### Testing and verification

- Created a working branch (`s2-ex8`) based on Exercise 7.
- Generated the histogram directly using FFmpeg and inspected it in QuickTime Player.
- After resuming the exercise the following day, the test suite still reported 75 passing tests, corresponding to the previous implementation.
- Replaced the three Python files with the Exercise 8 versions and rebuilt Docker. The complete test suite then passed: **79 tests in 1.01 seconds**.
- Tested the new endpoint using the real Big Buck Bunny video:

```bash
curl -f -sS -X POST "http://localhost:8000/video/histogram" \
  -F "file=@videos/bbb_20s.mp4" \
  --output videos/bbb_histogram_api.mp4
```

### Experimental results

Both the direct FFmpeg output and the API-generated output were opened in QuickTime Player. All three stacked YUV histograms were visible. The outputs were visually consistent; no pixel-by-pixel comparison was performed.

The screenshot for the submission is [evidence/s2-ex8-histogram.png](evidence/s2-ex8-histogram.png). The generated videos remain local and should not be committed to GitHub.

### Conclusion

Exercise 8 was successfully implemented and verified using automated tests and a real Docker integration test. The FFmpeg filter was checked visually before and after integrating it into the API.

---

## Exercise 9 – GOP Explorer

### Objective

Implement an endpoint returning the frame type sequence (I, P and B) and encoded size of each frame. Encode Big Buck Bunny with different `-g` and `-bf` values and collect the results for a student-written interpretation.

### AI assistance

We continued the ChatGPT-assisted workflow used in the previous exercises. The AI proposed two H.264 encoding configurations, guided the Docker commands and prepared complete replacements for the three Python files based on Exercise 8. We supplied terminal screenshots of the encoding and test results for verification.

**AI-proposed encoding commands:**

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

The configurations and the decision to disable scene-cut detection and omit audio were proposed by the AI.

### Implementation

1. **FFmpeg service (`ffmpeg/server.py`)**
   - Added `get_video_gop()` to extract frame types and packet sizes from the first video stream using FFprobe.
   - Added the HTTP handler and registered `/video/gop`.
2. **FastAPI service (`app/main.py`)**
   - Added `POST /video/gop`, following the existing upload validation and forwarding pattern.
3. **Automated tests (`tests/test_api.py`)**
   - Added four tests covering success, empty and oversized uploads, and FFmpeg service errors using mocked responses.

### Testing and verification

- Created branch `s2-ex9` from Exercise 8.
- Encoded both videos and copied them out of the FFmpeg container before rebuilding Docker.
- Replaced the Python files and rebuilt the Docker services.
- Ran `docker compose run --rm api pytest -v`: **83 tests passed in 0.96 seconds**.
- Called the real endpoint for both videos and saved the JSON responses:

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

The per-frame evidence is saved in:

- [Video A: GOP 12, B-frames 0](evidence/s2-ex9-gop12-bf0.json)
- [Video B: GOP 48, B-frames 2](evidence/s2-ex9-gop48-bf2.json)

The video files remain local and are not intended to be committed to GitHub. The results above are transcribed from the actual API summaries shown in the terminal. The interpretation is reserved for the student, without AI, as required by the seminar instructions; it belongs in [README.md](README.md).

Codex re-ran the Docker test suite and confirmed **83 passing tests in 1.15 seconds**. Both live API responses matched the saved evidence.

---

## Exercise 10 – Prompt Battle

Both candidates use the Exercise 5 baseline at `4297a2e`. We chose `POST /video/tracks` and use the Exercise 5 Big Buck Bunny MP4 as the live test fixture.

### Shared prompt

> Using only the supplied Exercise 5 baseline (4297a2e), read P1/AI_CONTEXT.md and implement POST /video/tracks. Accept a multipart MP4 in the file field and return JSON with track_count and tracks. List each stream in FFprobe order with index, codec_type and codec_name. Follow the existing two-service architecture: FastAPI forwards the raw upload to POST /video/tracks on the FFmpeg service using urllib, and the FFmpeg service reads streams using FFprobe JSON. Return HTTP 400 for an empty upload, 413 above the existing upload limit and 502 when the FFmpeg service fails. Keep existing endpoints and dependencies intact. Change only P1/app/main.py and P1/ffmpeg/server.py. Provide the initial implementation as a unified diff or the two complete files.

### Codex run

Codex generated its initial patch in an isolated copy. The first test run inherited the current branch's 83 tests from the Docker image. Twelve tests for later exercises returned 404 because those endpoints are absent from the Exercise 5 snapshot. Mounting the Exercise 5 test files plus the four existing track tests corrected the setup. The patch required no code changes.

### Claude run

Claude received the same baseline archive and shared prompt, along with Codex's earlier progress summary. The interface showed Sonnet 5.5 Medium. Claude reported 67 passing baseline tests and a successful live run with a synthetic four-track clip using the two Python services directly. It also reported checking empty and oversized uploads, invalid media and an unavailable backend. It exported its first implementation as a patch and reported zero fixes.

### Common verification

We applied the original Claude patch to a fresh copy of the Exercise 5 baseline. We ran both original implementations with the same Docker images and the same 71 tests, including the four track tests. Both passed and returned HTTP 200 with identical JSON for the Exercise 5 Big Buck Bunny MP4. Neither candidate required code fixes during the comparison. See the [test output](evidence/s2-ex10-tests.txt) and [live response](evidence/s2-ex10-tracks.json).
