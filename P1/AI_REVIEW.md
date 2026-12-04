# AI Infrastructure Review

## 1. Initial Infrastructure

The original Dockerfiles and Docker Compose configuration were reviewed using AI to identify possible improvements related to image size, security, layer caching, secrets and service reliability.

The initial Docker images had the following sizes:

| Image | Content size |
|---|---:|
| p1-api | 133 MB |
| p1-ffmpeg | 272 MB |
| **Total** | **405 MB** |

## 2. AI Suggestions and Decisions

| Suggestion | Decision | Reason |
|---|---|---|
| Use `python:3.12-slim` as the base image | Accepted | Provides a relatively lightweight Python environment while maintaining compatibility with the project's dependencies. |
| Separate dependency installation from application code | Accepted | Improves Docker layer caching because dependencies only need to be reinstalled when `requirements.txt` changes. This was already implemented. |
| Run containers as non-root users | Accepted | Reduces the privileges available to the application processes and improves container security. |
| Use `--no-install-recommends` when installing FFmpeg | Accepted | Avoids installing unnecessary recommended packages and reduces the FFmpeg image size. |
| Add an FFmpeg health check | Accepted | Allows Docker Compose to wait until the FFmpeg service is ready before starting the API. |
| Switch to Alpine-based images | Rejected | Could introduce compatibility issues with Python dependencies and system libraries. The existing slim images already provide a good balance between size and compatibility. |
| Remove tests from the API image | Rejected | The assignment requires running pytest inside Docker using `docker compose run --rm api pytest`. Removing the tests would break this workflow. |
| Use multi-stage builds | Rejected | The current Dockerfiles do not require a separate compilation stage, so the added complexity would provide limited benefits. |
| Introduce additional secrets management | Not necessary | The current application does not use passwords, API keys or other credentials that need to be stored in the Compose configuration. |

## 3. Implemented Changes

### API Dockerfile

The API container was modified to:

- Create a dedicated non-root user called `app`.
- Change ownership of the application directory to that user.
- Run Uvicorn using the non-root user.
- Set `PYTHONDONTWRITEBYTECODE=1` to avoid generating Python bytecode files.
- Set `PYTHONUNBUFFERED=1` to make application logs appear immediately.

The existing dependency installation order was preserved to maintain Docker layer caching.

### FFmpeg Dockerfile

The FFmpeg container was modified to:

- Install FFmpeg using `--no-install-recommends`.
- Continue removing the APT package lists after installation.
- Create a dedicated non-root user.
- Run the Python HTTP server using that user.

### Docker Compose

A health check was added to the FFmpeg service.

The API now uses:

```yaml
depends_on:
  ffmpeg:
    condition: service_healthy
```

This ensures that the API starts only after the FFmpeg service has passed its health check.

## 4. Image Size Comparison

The Docker images were measured before and after the improvements using `docker images`.

| Image | Before | After | Reduction |
|---|---:|---:|---:|
| p1-api | 133 MB | 130 MB | 3 MB |
| p1-ffmpeg | 272 MB | 208 MB | 64 MB |
| **Total** | **405 MB** | **338 MB** | **67 MB** |

The combined content size decreased by approximately 16.5%.

The largest improvement was in the FFmpeg image, which decreased by approximately 23.5%.

The API image only decreased slightly. The main purpose of its changes was improving security rather than reducing image size.

## 5. Verification

After applying the changes, both images were rebuilt using:

```bash
docker compose build --no-cache
```

The services were started using:

```bash
docker compose up -d
```

The following checks were performed:

- Both containers started successfully.
- The FFmpeg container reported a healthy status.
- The API container started after FFmpeg became healthy.
- Both containers were verified to run as non-root users (UID 100).
- The `/health` endpoint returned a successful response.
- The `/ffmpeg/health` endpoint successfully communicated with the FFmpeg service.
- All 49 automated tests passed inside Docker.
- Total code coverage remained at 94%.

## 6. Conclusion

The infrastructure review resulted in improvements to container security, startup reliability and image size.

The most significant size reduction came from optimizing the FFmpeg package installation. Running both services as non-root users also improved security without affecting their functionality.

Some AI suggestions were deliberately rejected because they introduced unnecessary complexity or could interfere with existing requirements.

The final implementation preserves the application's functionality, with all 49 tests passing and total image content size reduced from 405 MB to 338 MB.