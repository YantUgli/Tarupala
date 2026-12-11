# Built from tools/simulator (compose.yaml, profile demo). Standard library only: nothing installed at run time.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system --no-create-home --uid 10001 simulator
WORKDIR /app
COPY simulator/ ./simulator/
USER simulator
CMD ["python", "-m", "simulator"]
