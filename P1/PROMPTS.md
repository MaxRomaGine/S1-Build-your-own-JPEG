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
