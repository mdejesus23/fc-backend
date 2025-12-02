# Use official Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy files
COPY . /app

# Install dependencies (including gunicorn)
RUN pip install --no-cache-dir -r requirements.txt

# Expose port
EXPOSE 8080

# Production command using gunicorn
CMD ["gunicorn", "-b", "0.0.0.0:8080", "app:app", "--workers", "2"]
