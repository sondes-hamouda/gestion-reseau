# Dockerfile for pc5_simulator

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
COPY pc6_simulator.py /app/

# Copy startup script
COPY start.sh /start.sh
RUN chmod +x /start.sh

# Install Python dependencies
RUN pip install --no-cache-dir flask prometheus_client psutil requests

# Expose Prometheus and Flask ports
EXPOSE 9144
EXPOSE 7046

# Use the startup script
CMD ["/start.sh"]

