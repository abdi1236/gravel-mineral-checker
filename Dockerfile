FROM python:3.9-slim

WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Create necessary directories
RUN mkdir -p /app/backend/data/processed
RUN mkdir -p /app/public

# Set environment variables
ENV PYTHONPATH=/app
ENV FLASK_APP=/app/backend/app.py
ENV PORT=8080

# Make start script executable
RUN chmod +x /app/start.sh

# Generate fallback data in case scraper fails
RUN cd /app/backend && python -c "from fallback_data import save_fallback_data; save_fallback_data()"

# Expose the port
EXPOSE 8080

# Run the start script
CMD ["/bin/bash", "/app/start.sh"]
