"""Run with Python 3 from any directory after downloading all three parts."""
from pathlib import Path
import hashlib, shutil, tempfile, zipfile

out = Path(__file__).resolve().with_name("CARR_V3_archive_20261228_044257.zip")
expected = "7fc8743ecf4dc7df5c5ef0a8245f46a0b64afd75109b325311139b84493bf196"
if out.exists():
    if hashlib.sha256(out.read_bytes()).hexdigest() != expected:
        raise SystemExit("Existing file differs. Move it before restoring.")
else:
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        tmp = Path(temp) / out.name
        with tmp.open("xb") as dst:
            for i in (1, 2, 3):
                with Path(str(out) + f".{i:03d}").open("rb") as src:
                    shutil.copyfileobj(src, dst)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != expected:
            raise SystemExit("Archive SHA256 mismatch")
        with zipfile.ZipFile(tmp) as z:
            for line in z.read("SHA256SUMS.txt").decode().splitlines():
                digest, name = line.split("  ", 1)
                if hashlib.sha256(z.read(name)).hexdigest() != digest:
                    raise SystemExit("File checksum mismatch: " + name)
        with out.open("xb") as dst, tmp.open("rb") as src:
            shutil.copyfileobj(src, dst)
print("Verified:", out)
