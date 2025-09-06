# Dockerfile for sensor1

FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    procps \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy simulator code into container
COPY sensor1-simulator.py /app/

# Copy startup script
COPY start.sh /start.sh
RUN chmod +x /start.sh

# ✅ Install Python dependencies (ajout de elasticsearch)
RUN pip install --no-cache-dir flask prometheus_client psutil requests elasticsearch

# Copy environment file
COPY main.env ./main.env

# Expose ports
EXPOSE 7010
EXPOSE 9110

# Start the service
CMD ["/start.sh"]

