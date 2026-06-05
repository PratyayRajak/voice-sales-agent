# Base image using official Python runtime
FROM python:3.11-slim as builder

# Install system build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set up working directory
WORKDIR /app

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Copy project files for dependency installation
COPY pyproject.toml .
COPY src/ ./src/

# Install dependencies using project specifications
# We install setuptools/wheel first then pip install project
RUN pip install --no-cache-dir setuptools wheel && \
    pip install --no-cache-dir .

# Final stage
FROM python:3.11-slim

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy installed python package from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy app code
COPY src/ ./src/
COPY config/ ./config/
COPY main.py ./main.py

# Set env variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Run orchestrator entrypoint or API (default CMD)
EXPOSE 8000
CMD ["python", "main.py", "--http"]
