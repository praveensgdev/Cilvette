"""Run via docker exec inside an isolated, offline app."""
import hashlib
import io
import os
from pathlib import Path
import sys
import time

import httpx
from pypdf import PdfReader

assert os.getuid() == 10001
client = httpx.Client(base_url="http://127.0.0.1:8080", timeout=45, headers={"X-VitaCraft": "1"})
for _ in range(60):
    try:
        client.get("/api/health").raise_for_status()
        break
    except httpx.ConnectError:
        time.sleep(1)
else:
    raise RuntimeError("No response from server")
assert "VitaCraft" in client.get("/").text
assert client.get("/api/missing").status_code == 404
path = "/api/resumes/11000000-0000-4000-8000-000000000001"
font = Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf").read_bytes()
face = "vc-" + hashlib.sha256(font).hexdigest()
if sys.argv[1] == "seed":
    assert client.post("/api/fonts", content=font).raise_for_status().json()["id"] == face
    doc = client.post("/api/import/json", content=Path("tests/fixtures/short.json").read_bytes()).raise_for_status().json()["document"]
    doc["presentation"] = {"font": face}
    client.put(path, json=doc, headers={"If-Match": "0"}).raise_for_status()
    client.post("/api/presets", json={"name":"Test", "presentation":doc["presentation"], "pdf":{}}).raise_for_status()
assert client.get("/api/design").json()["presets"][0]["presentation"]["font"] == face
stored = client.get(path).raise_for_status().json()
assert stored["revision"] == 1 and stored["document"]["presentation"]["font"] == face
pdf = client.post("/api/render", json=stored["document"]).raise_for_status()
assert "Sofía Müller" in PdfReader(io.BytesIO(pdf.content)).pages[0].extract_text()
print("Passed", sys.argv[1])
