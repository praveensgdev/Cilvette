"""Package a tested, locally loaded single-platform image without registry access."""
import hashlib
from pathlib import Path
import shutil
import subprocess

IMAGE = "vitacraft:0.1.0-rc.2"
ROOT = Path(__file__).resolve().parents[1]


def main():
    identity, arch = subprocess.check_output([
        "docker", "image", "inspect", "--format", "{{.Id}} {{.Architecture}}", IMAGE
    ], text=True).strip().split()
    out = ROOT / "output" / (IMAGE.replace(":", "-") + "-" + arch)
    out.mkdir(parents=True, exist_ok=False)
    for item in ["distribution/compose.yaml", "docs/operations.md", "THIRD_PARTY_NOTICES.md"]:
        shutil.copyfile(ROOT / item, out / Path(item).name)
    (out / "image-id.txt").write_text(identity + "\n")
    subprocess.run(["docker", "image", "save", "-o", str(out / "image.tar"), IMAGE], check=True)
    lines = []
    for path in sorted(out.iterdir()):
        with path.open("rb") as stream:
            lines.append(hashlib.file_digest(stream, "sha256").hexdigest() + "  " + path.name)
    (out / "SHA256SUMS").write_text("\n".join(lines) + "\n", newline="\n")
    print(out)


if __name__ == "__main__":
    main()
