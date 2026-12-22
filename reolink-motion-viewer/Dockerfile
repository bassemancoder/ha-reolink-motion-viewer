ARG BUILD_FROM
FROM ${BUILD_FROM}

ENV LANG=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# ffmpeg is used for thumbnails + clip remux; tzdata lets a configured IANA timezone
# resolve for both the container clock and Python's zoneinfo.
RUN apk add --no-cache ffmpeg tzdata

WORKDIR /app

# Install Python deps first for better layer caching.
COPY requirements.txt /app/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /app/requirements.txt

# Application code + pre-built web bundle.
COPY backend/ /app/backend/
COPY web/ /app/web/
COPY config.yaml /app/config.yaml
COPY run.sh /run.sh
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]
