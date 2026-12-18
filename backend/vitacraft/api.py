import hashlib
from typing import Literal
import yaml
from .portable import markdown_text
from pydantic import Field
from fastapi.responses import FileResponse
from .design import ROOT, TEMPLATES, Model, Paper, Presentation, catalog, font_root
import asyncio
import json
import os
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .render import Resume

app = FastAPI(docs_url=None, redoc_url=None)
jobs = asyncio.Semaphore(1)


@contextmanager
def database():
    root = Path(os.getenv("VITACRAFT_DATA", "data"))
    root.mkdir(exist_ok=True)
    connection = sqlite3.connect(root / "resumes.sqlite")
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > 1:
                raise RuntimeError("Newer VitaCraft database. Use the matching image.")
            if version == 0:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("""CREATE TABLE IF NOT EXISTS resumes (
                id TEXT PRIMARY KEY, document TEXT NOT NULL, revision INTEGER NOT NULL,
                updated TEXT NOT NULL)""")
                connection.execute("CREATE TABLE IF NOT EXISTS presets (name TEXT PRIMARY KEY, body TEXT NOT NULL)")
                connection.execute("PRAGMA user_version = 1")
            yield connection
    finally:
        connection.close()


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method != "GET":
        origin = request.headers.get("origin")
        if origin and origin != "http://" + request.headers["host"]:
            return Response(status_code=403)
        if request.headers.get("x-vitacraft") != "1":
            return Response(status_code=403)
        limit = 5000000 if request.url.path in ("/api/reconstruct", "/api/extract", "/api/fonts", "/api/import/pdf") else 1000000 if request.url.path.startswith("/api/import/") else 256000
        size = request.headers.get("content-length", "0" if request.method == "DELETE" else "")
        if not size.isdecimal() or len(size) > 9 or int(size) > limit:
            return JSONResponse({"detail": "File or document exceeds the size limit."}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; font-src 'self' blob:; frame-ancestors 'none'"
    return response


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.exception_handler(RequestValidationError)
async def invalid(request, error):
    first = error.errors()[0]
    field = ".".join(map(str, first["loc"][1:]))
    return JSONResponse({"detail": f"{field} — {first['msg']}"}, 422)


@app.get("/api/health")
def health():
    with database() as db:
        db.execute("SELECT id, document, revision, updated FROM resumes LIMIT 0")
        db.execute("SELECT name, body FROM presets LIMIT 0")
    return {"status": "ok"}


@app.get("/api/resumes")
def listing():
    with database() as db:
        return [dict(row) for row in db.execute("""
            SELECT id, revision, updated, json_extract(document,'$.name') AS name,
            json_extract(document,'$.content.basics.name') AS candidate
            FROM resumes ORDER BY updated DESC""")]


@app.get("/api/resumes/{key}")
def read(key: UUID):
    with database() as db:
        row = db.execute("SELECT * FROM resumes WHERE id=?", (str(key),)).fetchone()
        if not row:
            raise HTTPException(404, "Resume no longer exists.")
        return {"revision": row["revision"], "document": Resume.model_validate_json(row["document"]).model_dump(exclude_none=True)}


@app.put("/api/resumes/{key}")
def save(key: UUID, document: Resume, if_match: int = Header()):
    body = document.model_dump_json()
    with database() as db:
        if if_match == 0:
            result = db.execute("INSERT OR IGNORE INTO resumes VALUES (?,?,1,strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                                (str(key), body))
        else:
            result = db.execute("""UPDATE resumes SET document=?, revision=revision+1,
                updated=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND revision=?""",
                                (body, str(key), if_match))
        if not result.rowcount:
            row = db.execute("SELECT document,revision FROM resumes WHERE id=?", (str(key),)).fetchone()
            if row and row["document"] == body and row["revision"] == if_match + 1:
                return {"revision": row["revision"]}
            raise HTTPException(412, "Changed elsewhere. Save a copy to keep your edits.")
        return {"revision": if_match + 1}


@app.delete("/api/resumes/{key}")
def delete(key: UUID, if_match: int = Header()):
    with database() as db:
        if not db.execute("DELETE FROM resumes WHERE id=? AND revision=?", (str(key), if_match)).rowcount:
            raise HTTPException(412, "Resume changed. Reload the list before deleting.")


async def run_job(mode, data):
    try:
        await asyncio.wait_for(jobs.acquire(), timeout=4)
    except TimeoutError:
        raise HTTPException(503, "Renderer busy. Please retry.")
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "vitacraft.job", mode,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL)
        try:
            output, _ = await asyncio.wait_for(process.communicate(data), timeout=15)
        except TimeoutError:
            raise HTTPException(408, "Processing timed out.")
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()
        if process.returncode and mode.startswith("import-"):
            raise HTTPException(422, "Could not read this file. Check for damage or encryption.")
        if process.returncode and mode.startswith("layout:"):
            raise HTTPException(422, "Use a simple unrotated text PDF with readable text on each page (1–10 pages, up to 40,000 characters). Try Import resume for complex layouts.")
        if process.returncode and mode == "font":
            raise HTTPException(422, "Use a static, embeddable Latin TTF or OTF face.")
        if process.returncode:
            raise HTTPException(422, "Use a readable text PDF of 1–10 pages, up to 40,000 characters."
                                if mode == "extract" else "Could not render this resume.")
        return output
    finally:
        jobs.release()


@app.post("/api/render")
async def preview(document: Resume):
    return Response(await run_job("render", document.model_dump_json().encode()), media_type="application/pdf")


@app.post("/api/reconstruct")
async def reconstruct(request: Request, fallback: str = "Liberation Sans"):
    from .design import FONTS
    if fallback not in FONTS:
        raise HTTPException(422, "Select a bundled typeface.")
    return Response(await run_job("layout:" + fallback, await request.body()), media_type="application/json")


@app.post("/api/extract")
async def extract(request: Request):
    return {"text": (await run_job("extract", await request.body())).decode()}


@app.post("/api/import/{kind}")
async def import_file(kind: Literal["json", "yaml", "md", "pdf"], request: Request):
    result = json.loads(await run_job("import-" + kind, await request.body()))
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result


@app.post("/api/export/{kind}")
def export_file(kind: Literal["json", "yaml", "md"], document: Resume):
    if kind == "md":
        return Response(markdown_text(document), media_type="text/markdown")
    if kind == "yaml":
        return Response(yaml.safe_dump(document.model_dump(exclude_none=True), allow_unicode=True,
                                       sort_keys=False), media_type="application/yaml")
    return Response(document.model_dump_json(exclude_none=True, indent=2), media_type="application/json")


class Preset(Model):
    name: str = Field(min_length=1, max_length=80)
    presentation: Presentation
    pdf: Paper


@app.get("/api/design")
def design_catalog():
    with database() as db:
        presets = [json.loads(row["body"]) for row in db.execute("SELECT body FROM presets ORDER BY name")]
    return {"templates": list(TEMPLATES.values()), "fonts": catalog(), "presets": presets}


@app.get("/api/templates/{key}/thumbnail")
def thumbnail(key: str):
    if key not in TEMPLATES:
        raise HTTPException(404)
    return FileResponse(ROOT / key / "thumbnail.png")


@app.post("/api/validate-design")
def validate_design(design: Presentation):
    return {"valid": True}


@app.post("/api/presets")
def save_preset(preset: Preset):
    with database() as db:
        try:
            db.execute("INSERT INTO presets VALUES (?,?)", (preset.name, preset.model_dump_json(exclude_none=True)))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Choose another preset name.")


@app.post("/api/fonts")
async def upload_font(request: Request):
    data = await request.body()
    metadata = await run_job("font", data)
    key = "vc-" + hashlib.sha256(data).hexdigest()
    directory = font_root()
    directory.mkdir(parents=True, exist_ok=True)
    # Publish the catalog record last so readers never observe a partial face.
    for suffix, payload in ((".font", data), (".json", metadata)):
        staged = directory / (key + ".tmp")
        staged.write_bytes(payload)
        staged.replace(directory / (key + suffix))
    return {"id": key}


if Path("static").exists():
    app.mount("/", StaticFiles(directory="static", html=True))
