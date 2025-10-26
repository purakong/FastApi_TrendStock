# Dockerfile for FastAPI Backend
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install UV
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Copy project files
COPY pyproject.toml uv.lock* ./
COPY README.md ./
COPY logger.py ./
COPY backend ./backend
COPY frontend_new ./frontend_new
COPY parser ./parser
COPY strategy ./strategy
COPY .env* ./

# Create necessary directories
RUN mkdir -p cache/watchlists cache/filters datas logs

# Install dependencies
RUN uv sync --frozen

# Expose port
EXPOSE 8000

# Run the application
CMD ["uv", "run", "python", "-m", "backend.main"]
