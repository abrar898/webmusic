"""Serve uploaded media with HTTP Range support so audio seeking works."""
import mimetypes
import os
import re

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.utils._os import safe_join

RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


def serve_media(request, path):
    try:
        full = safe_join(settings.MEDIA_ROOT, path)
    except Exception:
        raise Http404
    if not os.path.isfile(full):
        raise Http404

    size = os.path.getsize(full)
    ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
    match = RANGE_RE.fullmatch(request.headers.get("Range", "").strip())

    if not match or not any(match.groups()):
        resp = FileResponse(open(full, "rb"), content_type=ctype)
        resp["Accept-Ranges"] = "bytes"
        resp["Cache-Control"] = "public, max-age=86400"
        return resp

    start_s, end_s = match.groups()
    if start_s:
        start = int(start_s)
        end = min(int(end_s), size - 1) if end_s else size - 1
    else:  # suffix range: last N bytes
        start = max(size - int(end_s), 0)
        end = size - 1
    if start > end or start >= size:
        resp = HttpResponse(status=416)
        resp["Content-Range"] = f"bytes */{size}"
        return resp

    with open(full, "rb") as fh:
        fh.seek(start)
        data = fh.read(end - start + 1)
    resp = HttpResponse(data, status=206, content_type=ctype)
    resp["Content-Range"] = f"bytes {start}-{end}/{size}"
    resp["Accept-Ranges"] = "bytes"
    resp["Content-Length"] = str(len(data))
    resp["Cache-Control"] = "public, max-age=86400"
    return resp
