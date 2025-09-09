# 1. Koristi lagani Python image
FROM python:3.11-slim-bookworm

# 2. Instaliraj OS pakete potrebne za xhtml2pdf / reportlab
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends \
    build-essential \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# 3. Postavi radni direktorijum
WORKDIR /app

# 4. Kopiraj requirements i instaliraj zavisnosti
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt

# 5. Kopiraj ceo projekat (main.py, templates/, static/, itd.)
COPY . .

# 6. Kreiraj non-root korisnika za sigurnost
RUN useradd -m appuser
USER appuser

# 7. Expose port za FastAPI
EXPOSE 8000

# 8. Komanda za pokretanje aplikacije
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
