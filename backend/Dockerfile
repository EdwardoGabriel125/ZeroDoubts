FROM python:3.12-slim AS base

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por \
    && rm -rf /var/lib/apt/lists/*

# O projeto roda em CPU. Instalar o torch CPU-only evita baixar os pacotes
# nvidia_* (centenas de MB) e reduz o tamanho da imagem.
RUN pip install --no-cache-dir --retries 5 --timeout 60 \
    --index-url https://download.pytorch.org/whl/cpu \
    torch==2.2.2

COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 --timeout 60 -r requirements.txt

FROM base AS dev

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS build

COPY . . 

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]