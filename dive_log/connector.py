"""Private, read-first integration with the bundled PADI-MCP logbook service."""
import asyncio
import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path

from aiohttp import web


class Connector:
    def __init__(self, database):
        self.database = database
        self.lock = asyncio.Lock()
        self.process = None
        self.account = None
        self.write = False
        with database() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS padi_identity(id TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS padi_records(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS padi_writes(source TEXT PRIMARY KEY, dive_id INTEGER);
            """)

    async def close(self):
        if self.process and self.process.returncode is None:
            self.process.kill()
            await self.process.wait()
        self.process = self.account = None
        self.write = False

    async def call(self, command, args):
        if not self.process:
            raise web.HTTPConflict(text="Connect your PADI account first.")
        try:
            async with asyncio.timeout(100):
                self.process.stdin.write((json.dumps({"command":command,"args":args})+"\n").encode())
                await self.process.stdin.drain()
                reply = json.loads(await self.process.stdout.readline())
        except (TimeoutError, OSError, ValueError):
            await self.close()
            raise web.HTTPBadGateway(text="The local PADI connection stopped. Reconnect and import to check your logbook.")
        if "error" in reply:
            raise web.HTTPBadGateway(text="PADI could not complete the request. Check your PADI sign-in or try importing again later.")
        return reply["result"]

    async def connect(self, req):
        data = await req.json()
        email, password = data.get("email"), data.get("password")
        if not isinstance(email,str) or not email.strip() or not isinstance(password,str) or not password:
            raise web.HTTPBadRequest(text="Enter your PADI email and password.")
        async with self.lock:
            await self.close()
            try:
                self.process = await asyncio.create_subprocess_exec("node", str(Path(__file__).with_name("bridge.mjs")),
                    stdin=-1, stdout=-1, stderr=-3, limit=32*1024*1024)
                write = data.get("write") is True
                info = await self.call("connect", {"email":email.strip(),"password":password,"write":write})
                account = info["account"]
                if not account:
                    raise web.HTTPBadGateway(text="PADI did not identify this account.")
                with self.database() as db:
                    row = db.execute("SELECT id FROM padi_identity").fetchone()
                    if row and row[0] != account:
                        raise web.HTTPConflict(text="This archive belongs to a different PADI account.")
                    db.execute("INSERT OR IGNORE INTO padi_identity VALUES (?)",(account,))
                self.account, self.write = account, write
            except BaseException:
                await self.close()
                raise
            return web.json_response({"write":self.write})

    async def disconnect(self, req):
        async with self.lock:
            await self.close()
            return web.json_response({})

    async def refresh(self):
        offset, total, records = 0, None, {}
        while True:
            page = await self.call("export",{"offset":offset})
            if total is None:
                total = page["total"]
            if total != page["total"]:
                break
            for dive in page["dives"]:
                records[dive["id"]] = dive
            offset += len(page["dives"])
            if page["next"] is None:
                if len(records) == total == offset:
                    with self.database() as db:
                        db.executemany("INSERT OR REPLACE INTO padi_records VALUES (?,?)",
                            [(key,json.dumps(value)) for key,value in records.items()])
                    return records
                break
            if not page["dives"] or page["next"] != offset or offset >= total:
                break
        raise web.HTTPConflict(text="The PADI list changed during import. Import again for a complete snapshot.")

    async def import_all(self, req):
        async with self.lock:
            records = await self.refresh()
            return web.json_response({"count":len(records)})

    async def stored(self, req):
        with self.database() as db:
            dives = [json.loads(row[0]) for row in db.execute("SELECT payload FROM padi_records ORDER BY id")]
        return web.json_response({"dives":dives,"connected":bool(self.account),"write":self.write})

    async def create(self, req):
        data = await req.json()
        try:
            day = date.fromisoformat(data["date"]).isoformat()
            site, clock = data["site"].strip(), data["time"]
            title, kind = data["title"].strip(), data["kind"]
            depth, minutes = float(data["depth"]), int(data["minutes"])
            if (not site or not title or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",clock)
                or day > date.today().isoformat() or not math.isfinite(depth) or depth <= 0 or minutes <= 0
                or kind not in ("Boat","BeachShore","Other")):
                raise ValueError()
        except (KeyError, AttributeError, TypeError, ValueError):
            raise web.HTTPBadRequest(text="Check date, start time, site, title, type, depth and duration.")
        key = hashlib.sha256(json.dumps([day,clock,site.casefold()]).encode()).hexdigest()
        async with self.lock:
            if not self.write:
                raise web.HTTPForbidden(text="Reconnect with permission to add a selected dive.")
            records = await self.refresh()
            with self.database() as db:
                prior = db.execute("SELECT dive_id FROM padi_writes WHERE source=?",(key,)).fetchone()
                if prior:
                    raise web.HTTPConflict(text="This dive has already been submitted. Check your PADI list.")
                for d in records.values():
                    if d.get("date") == day and (d.get("time_in","")[:5] == clock or
                        (str(d.get("location","")).strip().casefold()==site.casefold() and
                         d.get("bottom_time_min")==minutes and d.get("max_depth")==depth)):
                        raise web.HTTPConflict(text="A matching dive already exists in PADI.")
                db.execute("INSERT INTO padi_writes VALUES (?,NULL)",(key,))
            try:
                dive = await self.call("create",{"title":title,"date":day,"location":site,"time_in":clock,
                    "max_depth":depth,"bottom_time_min":minutes,"dive_type":kind,"units":"metric"})
                dive_id = int(dive["id"])
                with self.database() as db:
                    db.execute("UPDATE padi_writes SET dive_id=? WHERE source=?",(dive_id,key))
                    db.execute("INSERT OR REPLACE INTO padi_records VALUES (?,?)",(dive_id,json.dumps(dive)))
            except Exception:
                raise web.HTTPBadGateway(text="Creation was not confirmed. Import again and check PADI before any further action.")
            return web.json_response({"id":dive_id})
