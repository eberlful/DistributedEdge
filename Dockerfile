FROM python:3.12-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu chrony \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 edge \
 && useradd --system --uid 10001 --gid 10001 --no-create-home edge \
 && install -d -o edge -g edge -m 0700 /data
WORKDIR /app
COPY distributededge /app/distributededge
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_THREAD_LIMIT=1
USER 10001:10001
EXPOSE 8443
CMD ["python", "-m", "distributededge", "--config", "/config/node.json"]
