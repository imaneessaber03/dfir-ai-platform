FROM python:3.12-slim-bookworm
WORKDIR /app
RUN sed -i 's|http://deb.debian.org/debian-security|https://security.debian.org/debian-security|g;s|http://deb.debian.org|https://ftp.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::https::Timeout=15 -o Acquire::Retries=3 update --error-on=any \
    && apt-get -o Acquire::https::Timeout=15 -o Acquire::Retries=3 install -y --no-install-recommends sleuthkit e2fsprogs && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 dfir && mkdir /data && chown dfir:dfir /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
ENV DFIR_DATA=/data PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER dfir
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
