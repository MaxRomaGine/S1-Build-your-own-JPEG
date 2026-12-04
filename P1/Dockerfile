FROM python:3.12-slim

WORKDIR /app

ENV PYTHONPATH=/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application
COPY app/ ./app/
COPY services/ ./services/
COPY tests/ ./tests/

# Create a non-root user and give it ownership of the application
RUN addgroup --system app && \
    adduser --system --ingroup app app && \
    chown -R app:app /app

# Run the application as a non-root user
USER app

# Start FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]