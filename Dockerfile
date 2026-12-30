# Takes the newest LibreCrawl, applies our patch, and proves the result is slow
# enough. If the patch no longer fits or the check fails, the build stops and
# the version already running stays up.
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git patch && rm -rf /var/lib/apt/lists/*

ARG UPSTREAM=PhialsBasement/LibreCrawl
ARG BRANCH=main
# Changes when LibreCrawl changes, so Docker does not reuse an old download.
ADD https://api.github.com/repos/${UPSTREAM}/commits/${BRANCH} /tmp/newest.json
RUN git clone -q --depth 1 --branch ${BRANCH} https://github.com/${UPSTREAM}.git /app \
    && git -C /app rev-parse HEAD | tee /app/UPSTREAM_COMMIT && rm -rf /app/.git
WORKDIR /app
RUN pip install --no-cache-dir -r requirements.txt

COPY gentle.patch /tmp/gentle.patch
COPY gentle_tests.py tests/gentle_tests.py
RUN sed -i 's/\r$//' main.py src/crawler.py && patch -p1 --fuzz=0 < /tmp/gentle.patch

RUN useradd -r -u 1000 -m librecrawl && mkdir -p data && chown -R librecrawl:librecrawl /app
USER librecrawl
RUN python tests/gentle_tests.py

EXPOSE 5000
ENV FLASK_APP=main.py PYTHONUNBUFFERED=1
CMD ["python", "main.py"]
