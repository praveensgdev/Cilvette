import hashlib
from typing import Literal
import yaml
from .portable import markdown_text
from pydantic import Field
from fastapi.responses import FileResponse
from .design import ROOT, TEMPLATES, Model, Paper, Presentation, catalog, font_root
import asyncio
import json
import sys
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import storage
from .render import Resume

app = FastAPI(docs_url=None, redoc_url=None)
jobs = asyncio.Semaphore(1)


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
    storage.check_database()
    return {"status": "ok"}


@app.get("/api/resumes")
def listing():
    return storage.list_resumes()


@app.get("/api/resumes/{key}")
def read(key: UUID):
    saved = storage.read_resume(str(key))
    if saved is None:
        raise HTTPException(404, "Resume no longer exists.")
    revision, body = saved
    return {"revision": revision, "document": Resume.model_validate_json(body).model_dump(exclude_none=True)}


@app.put("/api/resumes/{key}")
def save(key: UUID, document: Resume, if_match: int = Header()):
    revision = storage.save_resume(str(key), document.model_dump_json(), if_match)
    if revision is None:
        raise HTTPException(412, "Changed elsewhere. Save a copy to keep your edits.")
    return {"revision": revision}


@app.delete("/api/resumes/{key}")
def delete(key: UUID, if_match: int = Header()):
    if not storage.delete_resume(str(key), if_match):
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
    return {"templates": list(TEMPLATES.values()), "fonts": catalog(), "presets": storage.list_presets()}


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
    if not storage.create_preset(preset.name, preset.model_dump_json(exclude_none=True)):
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
