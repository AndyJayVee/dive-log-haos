FROM node:24-bookworm-slim AS padi
WORKDIR /opt/padi
ADD https://codeload.github.com/Mrc527/PADI-MCP/tar.gz/bad384dea3074ecf52a4dc7ec2f49a4bcbd79d84 /tmp/padi.tar.gz
RUN tar xzf /tmp/padi.tar.gz --strip-components=1 -C /opt/padi \
 && npm ci --ignore-scripts && npm run build && npm prune --omit=dev --ignore-scripts

FROM python:3.12-slim-bookworm
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers DISPLAY=:91 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir playwright==1.58.0 'aiohttp>=3.12,<4' \
 && playwright install --with-deps firefox \
 && apt-get update && apt-get install -y --no-install-recommends novnc x11vnc xvfb x11-utils util-linux \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home diver \
 && mkdir -p /app/www/desktop \
 && cp -RL /usr/share/novnc/vnc.html /usr/share/novnc/app /usr/share/novnc/core /usr/share/novnc/vendor /app/www/desktop/
COPY --from=padi /usr/local/bin/node /usr/local/bin/node
COPY --from=padi /opt/padi /opt/padi
WORKDIR /app
COPY www/ www/
COPY icon.png www/icon.png
COPY bridge.mjs connector.py server.py scroll.js start.sh ./
CMD ["sh", "start.sh"]
