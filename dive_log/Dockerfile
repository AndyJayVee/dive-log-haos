FROM python:3.12-slim-bookworm
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers DISPLAY=:91 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir playwright==1.58.0 'aiohttp>=3.12,<4' \
 && playwright install --with-deps firefox \
 && apt-get update && apt-get install -y --no-install-recommends novnc x11vnc xvfb x11-utils util-linux \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home diver \
 && mkdir -p /app/www/desktop \
 && cp -RL /usr/share/novnc/vnc.html /usr/share/novnc/app /usr/share/novnc/core /usr/share/novnc/vendor /app/www/desktop/
WORKDIR /app
COPY www/ www/
COPY server.py scroll.js start.sh ./
CMD ["sh", "start.sh"]
