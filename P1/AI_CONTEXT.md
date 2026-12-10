# AI Context – P1 / S2 MPEG-4 Lab

## 1. Project Overview

This repository contains a multimedia-processing project developed during the course.

The existing P1 implementation provides an HTTP API for image processing, Mini-JPEG encoding and JPEG vs JPEG2000 comparison.

S2 extends the same project with video-processing functionality using FFmpeg and MPEG-4 concepts.

**Important:** S2 must build on the existing P1 repository. Do not replace or unnecessarily restructure existing functionality.

## 2. Project Architecture

The project uses two Docker services:

### API service

- Framework: FastAPI.
- Entry point: `app/main.py`.
- Port: `8000`.
- Handles HTTP requests, input validation and response generation.
- Communicates with the FFmpeg service using Python's `urllib.request`.

### FFmpeg service

- Entry point: `ffmpeg/server.py`.
- Port: `8001` internally.
- Uses Python's built-in `http.server`.
- Executes FFmpeg through Python's `subprocess` module.
- Handles multimedia-processing operations.

### Communication

Both services run in separate Docker containers managed by Docker Compose.

The API accesses FFmpeg through the `FFMPEG_URL` environment variable.

Default Docker Compose address:

`http://ffmpeg:8001`

The API service depends on the FFmpeg service becoming healthy before starting.

## 3. Project Structure

```text
P1/
├── app/
│   ├── __init__.py
│   └── main.py
├── services/
│   ├── __init__.py
│   ├── color_translator.py
│   ├── jpeg_block.py
│   ├── jpeg_service.py
│   ├── rle.py
│   └── wavelet_codec.py
├── ffmpeg/
│   ├── Dockerfile
│   └── server.py
├── tests/
│   ├── test_api.py
│   └── test_migration.py
├── images/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
├── PROMPTS.md
├── AI_CONTEXT.md
├── AI_REVIEW.md
└── AI_ATTACKS.md
```

## 4. Coding Conventions

- Use Python for backend implementation unless there is a good reason not to.
- Follow PEP 8 conventions where practical.
- Use descriptive function and variable names.
- Add comments and docstrings when they improve understanding.
- Keep functions focused on a single responsibility.
- Avoid unnecessary dependencies.
- Reuse existing functionality instead of duplicating code.
- Handle errors explicitly and return appropriate HTTP status codes.
- Avoid changing unrelated parts of the application.

## 5. FastAPI Conventions

The main FastAPI application is defined in `app/main.py`.

Existing endpoint patterns include:

- `GET` for retrieving information and health checks.
- `POST` for processing uploaded files or receiving data.

Use FastAPI's existing mechanisms:

- `UploadFile` and `File` for file uploads.
- Pydantic models for structured JSON input.
- `HTTPException` for API errors.
- `Response` for returning generated files.

Validate user inputs before processing them.

Maintain consistent error handling and response formats.

## 6. FFmpeg Integration

FFmpeg is executed from the backend using Python's `subprocess.run()`.

Existing conventions include:

- Build commands as Python lists rather than shell strings.
- Use `capture_output=True`.
- Use `text=True` when reading textual output.
- Use `check=True` when a failed command should raise an exception.
- Handle `subprocess.CalledProcessError` where appropriate.
- Use temporary directories for intermediate processing files.
- Avoid storing generated media files permanently unless required.

Example:

```python
result = subprocess.run(
    [
        "ffmpeg",
        "-i", str(input_file),
        str(output_file),
    ],
    capture_output=True,
    text=True,
    check=True,
)
```

For FFmpeg operations performed by the separate service, implement the necessary HTTP handling in `ffmpeg/server.py` and expose the functionality through the FastAPI application.

Use the existing Docker networking configuration rather than hardcoding localhost addresses for inter-container communication.

## 7. Testing Conventions

The project uses:

- `pytest`
- FastAPI `TestClient`
- `pytest-cov`
- Python `unittest.mock`
- `monkeypatch`

There are two main types of tests:

### API tests – `tests/test_api.py`

Test endpoints using FastAPI's TestClient.

Verify:

- Successful responses.
- HTTP status codes.
- Response JSON and content types.
- Invalid input handling.
- Error handling when communicating with external services.

Use in-memory files and mock external HTTP requests when appropriate.

### Processing tests – `tests/test_migration.py`

Test individual processing functions and classes independently.

Verify:

- Correct output values.
- Expected array dimensions and data types.
- Invalid input handling.
- FFmpeg command construction.
- External command execution using mocks.

### Running tests

Inside the API container:

```bash
docker compose run --rm api pytest -v
```

Run the complete test suite with coverage:

```bash
docker compose run --rm api pytest \
  --cov=app \
  --cov=services \
  --cov-report=term-missing
```

Existing P1 baseline:

- 49 tests passing.
- 94% total code coverage.

Preserve existing tests and ensure new functionality does not break them.

## 8. Docker Conventions

The project uses Docker Compose to manage both services.

Start the application:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

Stop the application:

```bash
docker compose down
```

Both Dockerfiles use Python 3.12 slim-based images.

Both services run using non-root users.

The API Dockerfile copies the application, services and tests into the container.

The FFmpeg Dockerfile installs FFmpeg using APT.

When modifying dependencies, update `requirements.txt` if necessary.

Rebuild the relevant Docker image after modifying files copied into that image.

## 9. S2 Development Rules

When implementing the MPEG-4 exercises:

1. Extend the existing FastAPI application.
2. Keep P1 functionality working.
3. Reuse the existing Docker and FFmpeg architecture.
4. Implement new functionality as separate endpoints.
5. Keep processing logic separate from API route definitions when appropriate.
6. Use FFmpeg for video processing rather than reimplementing its functionality unnecessarily.
7. Validate uploaded files and processing parameters.
8. Handle FFmpeg execution failures properly.
9. Write automated tests for new endpoints and processing functions.
10. Document new functionality in the README.

Avoid unnecessary architectural changes or introducing additional services unless an exercise requires them.

## 10. AI Agent Instructions

Before modifying the repository:

- Inspect the existing implementation.
- Read the relevant source files and tests.
- Understand how the existing API and FFmpeg services communicate.
- Follow the established coding and testing conventions.

When implementing a feature:

- Explain the intended changes.
- Modify only the necessary files.
- Preserve existing functionality.
- Add appropriate tests.
- Explain any new dependencies.
- Provide commands to verify the implementation.

Never claim that functionality works without actually verifying it.

Do not remove existing tests, screenshots or documentation without a clear reason.

Prioritize simple, understandable implementations over unnecessary complexity.

All AI-generated changes must be reviewed and manually verified before being committed.

## P2 working rules

- Build on the S2 routes and keep their behavior covered by the existing tests.
- Keep FFmpeg commands in the FFmpeg service. Reuse the codec and rendition settings across conversion, benchmark, and packaging where the output requirements match.
- Verify each codec with FFprobe on a real clip. Record command settings, fixture, and raw measurements for any benchmark. Confirm the full libvmaf filter is present before measuring VMAF.
- Keep generated videos, playlists, segments and recordings under the ignored `videos/` directory.
- Record the task, actual verification, and fixes in the agent log. Preserve the student's ownership of the Exercise 3 analysis, Exercise 7 decision and Exercise 10 reflection.
