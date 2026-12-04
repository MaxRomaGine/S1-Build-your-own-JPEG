FROM python:3.12-slim

# Install FFmpeg without unnecessary recommended packages
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the FFmpeg server
COPY server.py .

# Create a non-root user
RUN addgroup --system app && \
    adduser --system --ingroup app app && \
    chown -R app:app /app

# Run the server as a non-root user
USER app

CMD ["python", "server.py"]