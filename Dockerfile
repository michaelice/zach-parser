FROM python:3.11-slim-bookworm
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    ZACH_PARSER_RESOURCE_ROOT=/runtime ZACH_PARSER_OBJECT_ROOT=/state/objects \
    NLTK_DATA=/runtime/nltk_data TIKTOKEN_CACHE_DIR=/runtime/resources HOME=/tmp
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends gcc g++ libgomp1 libgl1 libglib2.0-0 libreoffice-writer libreoffice-impress libreoffice-draw fonts-dejavu-core fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY zach_parser ./zach_parser
RUN mkdir -p /state/objects && chown -R 65534:65534 /state
USER 65534:65534
EXPOSE 8080
CMD ["uvicorn","zach_parser.app:app","--host","0.0.0.0","--port","8080","--no-access-log"]
