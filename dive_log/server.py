import asyncio
import hashlib
import os
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlsplit

from connector import Connector
from aiohttp import web, WSMsgType
from playwright.async_api import async_playwright

DATA = Path(os.environ.get("DIVE_LOG_DATA", "/data/dive-log"))
WWW = Path(__file__).parent / "www"
PADI = "https://learning.padi.com/logbook"
SCROLL_SCRIPT = Path(__file__).with_name("scroll.js").read_text()
INGRESS = "172.30.32.2"


def database():
    conn = sqlite3.connect(DATA / "dives.sqlite3")
    conn.row_factory = sqlite3.Row
    return conn


class Session:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.processes = []
        self.driver = self.browser = self.context = None
        self.ticket = None
        self.page = None

    async def close(self):
        self.ticket = None
        try:
            if self.driver:
                await self.driver.stop()
        finally:
            self.driver = self.browser = self.context = self.page = None
            for proc in reversed(self.processes):
                if proc.returncode is None:
                    proc.terminate()
                    await proc.wait()
            self.processes.clear()

    async def start(self):
        if self.browser and self.browser.is_connected() and self.context.pages:
            return
        await self.close()
        try:
            xvfb = await asyncio.create_subprocess_exec("Xvfb", ":91", "-screen", "0", "1024x768x24", "-nolisten", "tcp")
            self.processes.append(xvfb)
            for _ in range(50):
                probe = await asyncio.create_subprocess_exec("xdpyinfo", stdout=-3, stderr=-3)
                if await probe.wait() == 0:
                    break
                await asyncio.sleep(.1)
            else:
                raise RuntimeError("Display failed to start")
            vnc = await asyncio.create_subprocess_exec("x11vnc", "-display", ":91", "-listen", "127.0.0.1",
                "-rfbport", "5901", "-nopw", "-forever", "-shared", "-no6", "-noxdamage", "-quiet", "-noclipboard")
            self.processes.append(vnc)
            self.driver = await async_playwright().start()
            self.browser = await self.driver.firefox.launch(headless=False, args=["--kiosk"])
            self.context = await self.browser.new_context(viewport={"width": 1000, "height": 700}, accept_downloads=False)
            self.page = await self.context.new_page()
            await self.page.goto(PADI, wait_until="commit", timeout=60000)
            if vnc.returncode is not None:
                raise RuntimeError("Display connection failed")
        except Exception:
            await self.close()
            raise

    async def preview(self):
        if not self.context:
            raise web.HTTPConflict(text="Open the PADI browser first.")
        for page in reversed(self.context.pages):
            if not await page.evaluate("document.visibilityState === 'visible'"):
                continue
            url = urlsplit(page.url)
            if url.scheme != "https" or not (url.hostname == "padi.com" or (url.hostname or "").endswith(".padi.com")):
                break
            if any(word in url.path.lower() for word in ("login", "signin", "authorize", "password")):
                break
            if await page.locator('input[type=password]:visible').count():
                break
            parts = []
            for frame in page.frames:
                host = urlsplit(frame.url).hostname or ""
                if host != "padi.com" and not host.endswith(".padi.com"):
                    continue
                if frame != page.main_frame and not await (await frame.frame_element()).is_visible():
                    continue
                selected, body = await frame.evaluate("() => [getSelection()?.toString().trim(), document.body?.innerText.trim()]")
                if selected:
                    return selected[:100000]
                if body:
                    parts.append(body)
            if parts:
                return "\n".join(parts)[:100000]
        raise web.HTTPConflict(text="Open a dive on the PADI website and finish signing in before reading it.")


session = Session()


@web.middleware
async def guard(req, handler):
    if req.remote != INGRESS:
        raise web.HTTPForbidden()
    if req.path == "/screen":
        token = req.query.get("ticket", "")
        if not session.ticket or time.monotonic() > session.ticket[1] or not secrets.compare_digest(token, session.ticket[0]):
            raise web.HTTPForbidden()
        session.ticket = None
    else:
        user = req.headers.get("X-Remote-User-Id", "")
        if not user:
            raise web.HTTPForbidden(text="Open Dive Log through your Home Assistant account.")
        if req.method == "POST" and req.headers.get("X-Dive-Log") != "1":
            raise web.HTTPForbidden()
        with database() as conn:
            if req.path in ("/api/open","/api/padi/connect") and req.method == "POST":
                conn.execute("INSERT OR IGNORE INTO owner VALUES(1, ?)", (user,))
            row = conn.execute("SELECT user FROM owner WHERE id=1").fetchone()
            if row and row["user"] != user:
                raise web.HTTPForbidden(text="This Dive Log belongs to another Home Assistant user.")
            if not row and req.path.startswith("/api/") and not (req.path in ("/api/dives","/api/padi/stored") and req.method == "GET"):
                raise web.HTTPForbidden()
    response = await handler(req)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def open_browser(req):
    async with session.lock:
        try:
            await session.start()
        except Exception as exc:
            print("Browser start failed:", type(exc).__name__, flush=True)
            raise web.HTTPServiceUnavailable(text="The PADI browser could not start or reach PADI. Try opening it again.")
        token = secrets.token_urlsafe(32)
        session.ticket = (token, time.monotonic() + 120)
        return web.json_response({"ticket": token})


async def close_browser(req):
    async with session.lock:
        await session.close()
    return web.json_response({})


async def scroll(req):
    data = await req.json()
    direction = {"up": -1, "down": 1}.get(data.get("direction"))
    if direction is None:
        raise web.HTTPBadRequest(text="Choose a scroll direction.")
    async with session.lock:
        if not session.context:
            raise web.HTTPConflict(text="Open the PADI browser first.")
        for page in reversed(session.context.pages):
            if not await page.evaluate("document.visibilityState === 'visible'"):
                continue
            frames = sorted(page.frames, key=lambda frame: frame == page.main_frame)
            for frame in frames:
                host = urlsplit(frame.url).hostname or ""
                if host != "padi.com" and not host.endswith(".padi.com"):
                    continue
                if frame != page.main_frame and not await (await frame.frame_element()).is_visible():
                    continue
                if await frame.evaluate(SCROLL_SCRIPT, direction):
                    return web.json_response({"moved": True})
            break
    return web.json_response({"moved": False})


async def preview(req):
    async with session.lock:
        return web.json_response({"text": await session.preview()})


async def archive(req):
    with database() as conn:
        if req.method == "POST":
            data = await req.json()
            title, text = data.get("title"), data.get("text")
            if not isinstance(title, str) or not isinstance(text, str) or not title.strip() or not text.strip() or len(title)>200 or len(text)>100000:
                raise web.HTTPBadRequest(text="Enter a title and review the dive text.")
            text = text.strip()
            key = hashlib.sha256(text.encode()).hexdigest()
            conn.execute("INSERT OR IGNORE INTO dives VALUES (?, ?, ?, CURRENT_TIMESTAMP)", (key,title.strip(),text))
        records = conn.execute("SELECT title, text, saved FROM dives ORDER BY saved DESC, rowid DESC")
        return web.json_response([dict(row) for row in records])


async def screen(req):
    reader, writer = await asyncio.open_connection("127.0.0.1", 5901)
    ws = web.WebSocketResponse(protocols=("binary",))
    tasks = []
    try:
        await ws.prepare(req)
        async def send():
            while chunk := await reader.read(65536):
                await ws.send_bytes(chunk)
        async def receive():
            async for msg in ws:
                if msg.type == WSMsgType.BINARY:
                    writer.write(msg.data)
                    await writer.drain()
        tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        writer.close()
        await ws.close()
    return ws


def app():
    with database() as conn:
        conn.executescript("CREATE TABLE IF NOT EXISTS owner(id INTEGER PRIMARY KEY, user TEXT NOT NULL);"
                           "CREATE TABLE IF NOT EXISTS dives(hash TEXT PRIMARY KEY,title TEXT,text TEXT,saved TEXT);")
    server = web.Application(middlewares=[guard], client_max_size=1024**2)
    connector = Connector(database)
    server.router.add_post("/api/padi/connect",connector.connect)
    server.router.add_post("/api/padi/disconnect",connector.disconnect)
    server.router.add_post("/api/padi/import",connector.import_all)
    server.router.add_post("/api/padi/create",connector.create)
    server.router.add_get("/api/padi/stored",connector.stored)
    server.router.add_post("/api/open",open_browser)
    server.router.add_post("/api/close",close_browser)
    server.router.add_post("/api/scroll",scroll)
    server.router.add_post("/api/preview",preview)
    server.router.add_get("/api/dives",archive)
    server.router.add_post("/api/dives",archive)
    server.router.add_get("/screen",screen)
    async def index(req):
        return web.FileResponse(WWW / "index.html")
    server.router.add_get("/",index)
    server.router.add_static("/", WWW)
    async def cleanup(_):
        await connector.close()
        await session.close()
    server.on_cleanup.append(cleanup)
    return server


if __name__ == "__main__":
    web.run_app(app(), port=8099, access_log=None)
