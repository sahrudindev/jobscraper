# Use official Playwright image with browsers pre-installed
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create volume mount point for data persistence
VOLUME ["/app/data"]

# Default command (can be overridden)
CMD ["python", "scraper.py"]
