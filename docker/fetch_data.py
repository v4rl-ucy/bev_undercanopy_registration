#!/usr/bin/env python3
"""Fetch only the files the registration pipeline reads (standard library only).

    python3 docker/fetch_data.py <data dir> [seasons] [views] [andreas]

The authors' three archives (Zenodo 14957101 and 13900977, 31 GB in total) are
read with HTTP range requests. The COLMAP databases and the photographs are
skipped: the authors ship the sparse models built from them, and the
coordinates read from the photographs in Images_LV95_batches.csv.
The bird's-eye-view (BEV) images of the apple farm come from the Google Drive
folder of the README. Finished files are kept, so the script can be rerun.
"""
import html
import io
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ZENODO = "https://zenodo.org/api/records/"
README = Path(__file__).resolve().parent.parent / "README.md"
BEV_FOLDERS = {
    "BEV_Kastelhof_Winter_gt": "17Tq8FCPpLo3anQ5iS4He8oDUVrb6TkcR",
    "BEV_Kastelhof_Summer_north_gt": "1Hd09fYkF7EpRYya4RGVDmoAiY0lVba7F",
    "BEV_Kastelhof_Summer_east_gt": "1_zvkaBSes-n05ZLpISRqF0_He1mGxYTR",
}
SKIPPED = (".db", ".jpg", ".zip", ".ssk", ".par")


def open_url(url, headers=None, tries=8):
    """GET an https URL and return its bytes and headers, with retries."""
    if not url.startswith("https://"):
        raise ValueError(url)
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(request, timeout=120) as reply:
                return reply.read(), reply.headers
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            if attempt == tries - 1:
                raise
            print(f"  retry after {err}", flush=True)
            time.sleep(5 * 2**min(attempt, 4))
    raise RuntimeError("unreachable")


class RemoteFile(io.RawIOBase):
    """Read-only, seekable view of a remote file, by HTTP ranges."""

    def __init__(self, url):
        super().__init__()
        self.url, self.pos = url, 0
        headers = open_url(url, {"Range": "bytes=0-0"})[1]
        self.size = int(headers["Content-Range"].split("/")[1])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def readinto(self, buffer):
        if self.pos >= self.size:
            return 0
        end = min(self.size, self.pos + len(buffer)) - 1
        data = open_url(self.url, {"Range": f"bytes={self.pos}-{end}"})[0]
        buffer[: len(data)] = data
        self.pos += len(data)
        return len(data)


def fetch_archive(url, out):
    with zipfile.ZipFile(io.BufferedReader(RemoteFile(url), 8 << 20)) as archive:
        members = [m for m in archive.infolist() if not m.is_dir() and not m.filename.lower().endswith(SKIPPED)]
        members.sort(key=lambda m: m.header_offset)
        print(f"{len(members)} files, {sum(m.file_size for m in members) / 1e6:.0f} MB", flush=True)
        for member in members:
            target = (out / member.filename).resolve()
            if out not in target.parents:
                raise ValueError(f"unsafe path {member.filename}")
            if target.exists() and target.stat().st_size == member.file_size:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            part = target.with_name(target.name + ".part")
            with archive.open(member) as src, part.open("wb") as dst:
                shutil.copyfileobj(src, dst, 8 << 20)
            part.rename(target)


def fetch_drive_folder(folder, out):
    page = open_url(f"https://drive.google.com/embeddedfolderview?id={folder}#list")[0].decode()
    files = re.findall(r'id="entry-([\w-]+)".*?flip-entry-title">([^<]+)<', page, re.S)
    out.mkdir(parents=True, exist_ok=True)
    print(f"{out.name}: {len(files)} images", flush=True)
    for file_id, name in files:
        target = out / Path(html.unescape(name)).name
        if target.exists():
            continue
        data = open_url(f"https://drive.google.com/uc?export=download&id={file_id}")[0]
        if not data.startswith(b"\x89PNG"):
            raise RuntimeError(f"{name}: Google Drive did not return an image; try again later")
        target.write_bytes(data)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cases = sys.argv[2:] or ["seasons", "views", "andreas"]
    if "andreas" in cases:
        print("Case_Opposite_View_andreas", flush=True)
        # The record is only reachable by the preview link printed in the README.
        link = re.search(r"records/13900977\?preview=1&(token=[\w.-]+)", README.read_text()).group(1)
        fetch_archive(f"{ZENODO}13900977/draft/files/Case_Opposite_View_andreas.zip/content?{link}", out)
    for case, name in (("seasons", "Case_Different_Seasons"), ("views", "Case_Perpendicular_View")):
        if case in cases:
            print(name, flush=True)
            fetch_archive(f"{ZENODO}14957101/files/{name}.zip/content", out)
    if "seasons" in cases or "views" in cases:
        for name, folder in BEV_FOLDERS.items():
            fetch_drive_folder(folder, out / "BEV_Kastelhof" / name)
    print("done")


if __name__ == "__main__":
    main()
