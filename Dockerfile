FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir '.[postgres]'

ENV DJLIB_API_HOST=0.0.0.0
EXPOSE 8000
CMD ["uvicorn", "dj_library.adapters.inbound.http.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
