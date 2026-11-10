# Third-party notices

Lecture Hub is MIT-licensed. It uses these components at run time (all permissive unless noted):

| Component | License | Use |
|---|---|---|
| typer, PyYAML, python-ulid, keyring | MIT / BSD | command line, settings, ids, credential store |
| numpy, PyAudioWPatch | BSD / MIT | recording |
| httpx, websockets, google-cloud-speech | BSD / Apache-2.0 | speech services |
| pypdfium2 (PDFium) | Apache-2.0 / BSD-3-Clause | reading PDF text and page images |
| Pillow | HPND | page images |
| python-pptx, olefile | MIT / BSD | slides, HWP text |
| FastAPI, uvicorn, Jinja2, pywebview | MIT / BSD | window and local pages |
| Pretendard font (src/lecturehub/ui/web/fonts) | SIL OFL 1.1 | UI font; license text included in that folder |

Development only (never shipped): PyMuPDF (AGPL-3.0) builds synthetic PDFs for tests.

Outside programs the app finds on your PC but does not bundle: ffmpeg / ffprobe (LGPL/GPL builds),
Codex CLI, Claude Code, Aside, Google Cloud CLI. Each has its own terms.
