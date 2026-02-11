FROM python:3.13-slim

# Create app directory
WORKDIR /banco_com_schemas

# Basic installations
RUN apt-get update && apt-get install -y curl build-essential

# Copy application
COPY . .

# Install dependencies
RUN pip install --upgrade pip
RUN pip install uv
RUN uv sync

# Add .venv/bin to the container PATH
ENV PATH="/banco_com_schemas/.venv/bin:$PATH"

# Default command
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
