FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY nfc-pc-helfer ./nfc-pc-helfer

ENV FILAMENT_DATA_DIR=/data
# Times are shown in this zone (E-284); change it in docker-compose.yml.
ENV TZ=Europe/Berlin
VOLUME ["/data"]

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
