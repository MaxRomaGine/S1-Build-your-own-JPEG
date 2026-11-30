# P1 – Docker and Multimedia Tools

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

The container uses the `linuxserver/ffmpeg:latest` image as its base image.

### Dockerfile

The Dockerfile is located in `ffmpeg/Dockerfile` and contains:

```dockerfile
FROM linuxserver/ffmpeg:latest
```

### Building the image

From the `P1` directory:

```bash
docker build -t ffmpeg-container ./ffmpeg
```

### Testing FFmpeg

To verify that FFmpeg is correctly installed and running inside the container:

```bash
docker run ffmpeg-container -version
```

The command successfully returned the FFmpeg version, build configuration and associated multimedia libraries.

### Results

FFmpeg was successfully executed inside the Docker container, returning version information and exiting with code 0.

![FFmpeg version running inside Docker](images/ffmpeg-version.png)

---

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