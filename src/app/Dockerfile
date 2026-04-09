# Builder
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements.txt .
# Instala as bibliotecas sem guardar lixo de cache
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Runtime
FROM python:3.11-slim
WORKDIR /app
# Copia apenas o que é essencial do estágio anterior
COPY --from=builder /install /usr/local
COPY app.py .

# Expõe a porta 8000
EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "3"]