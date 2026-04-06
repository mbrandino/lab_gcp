# Dockerfile para Produção
FROM python:3.9-slim

# Define o diretório de trabalho
WORKDIR /app

# Instala dependências do sistema necessárias para drivers de banco de dados (ex: psycopg2 para Postgres)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala dependências do Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY pipeline_robot.py .
COPY main.py .

# Define a variável de ambiente para que o Python não gere arquivos .pyc e use buffer de log
ENV PYTHONUNBUFFERED=1

# Comando para rodar a pipeline
CMD ["python", "main.py"]
