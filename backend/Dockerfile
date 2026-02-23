# Use official lightweight Python image (AMD64 for Cloud Run compatibility)
FROM --platform=linux/amd64 python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    PYTHONPATH=/app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd --create-home --shell /bin/bash app

# Set work directory
WORKDIR /app

# Change ownership of the work directory
RUN chown -R app:app /app

# Switch to non-root user
USER app

# Copy requirements first for better caching
COPY --chown=app:app requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Copy Firebase credentials if they exist
COPY --chown=app:app gestio-digital-firebase-adminsdk-fbsvc-4428de4bc5.json /app/serviceAccountKey.json

# Copy project
COPY --chown=app:app . .

# Set environment variable for Firebase credentials
ENV FIREBASE_SERVICE_ACCOUNT_PATH=/app/serviceAccountKey.json
# Add user's local bin to PATH for uvicorn
ENV PATH=/home/app/.local/bin:$PATH

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

# Command to run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
