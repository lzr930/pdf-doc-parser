FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV MPLBACKEND=Agg

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# OCR is optional. Uncomment when the image may install system packages.
# RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
#     && rm -rf /var/lib/apt/lists/*
# RUN pip install --no-cache-dir -r /app/requirements-ocr.txt

COPY . /app

ENTRYPOINT ["python", "/app/scripts/parse_pdf.py"]
CMD ["--input", "/input", "--output", "/app/output"]
