"""
FastAPI backend: image upload, wound detection + band-aid overlay, return processed image.
"""

import os
import uuid
from pathlib import Path

import cv2

if not hasattr(cv2, "imread"):
    raise ImportError(
        "OpenCV is not installed correctly (cv2.imread is missing). "
        "The PyPI package 'cv2' is a stub. Run: pip uninstall cv2 -y && pip install opencv-python-headless"
    )

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from cv_processor import process_image

app = FastAPI(title="FlocCare Wound Band-Aid API", version="1.0.0")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
IMAGES_DIR = Path(__file__).resolve().parent.parent / "images"
DEBUG = os.environ.get("FLOCCARE_DEBUG", "").lower() in ("1", "true", "yes")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_CONTENT = {"image/jpeg", "image/png", "image/webp"}


def get_extension(content_type: str) -> str:
    m = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    return m.get(content_type, ".jpg")


def _log(msg: str) -> None:
    if DEBUG:
        print(f"[process] {msg}")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/process")
async def process_upload(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_CONTENT:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported type. Use one of: {', '.join(ALLOWED_CONTENT)}",
        )
    ext = get_extension(file.content_type)
    name = f"{uuid.uuid4().hex}{ext}"
    upload_path = UPLOAD_DIR / name
    try:
        contents = await file.read()
        if len(contents) == 0:
            raise HTTPException(status_code=400, detail="Empty file")
        upload_path.write_bytes(contents)
        _log(f"image received: {len(contents)} bytes, saved to {upload_path.name}")
    except Exception as e:
        if DEBUG:
            print(f"[process] upload save error: {e}")
        raise HTTPException(status_code=400, detail=f"Failed to save upload: {e}")

    try:
        _log("processing started")
        result_bgr, wound_detected = process_image(upload_path)
        if result_bgr is None:
            raise ValueError("process_image returned None")
        if not hasattr(result_bgr, "shape") or len(result_bgr.shape) < 2:
            raise ValueError("process_image returned invalid array")
        success, buf = cv2.imencode(".jpg", result_bgr)
        if not success or buf is None:
            raise ValueError("imencode failed")
        body = buf.tobytes() if hasattr(buf, "tobytes") else bytes(buf)
        if len(body) == 0:
            raise ValueError("encoded image is empty")
        out_name = f"{uuid.uuid4().hex}.jpg"
        out_path = OUTPUT_DIR / out_name
        out_path.write_bytes(body)
        _log(f"result saved: {out_name}, wound_detected={wound_detected}, response size={len(body)}")
        return Response(
            content=body,
            media_type="image/jpeg",
            headers={
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
                "X-Output-Filename": out_name,
                "X-Wound-Detected": "true" if wound_detected else "false",
            },
        )
    except FileNotFoundError as e:
        _log(f"FileNotFoundError: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        _log(f"ValueError: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        if DEBUG:
            print(f"[process] error: {e}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


# Frontend: page routes and static assets (order matters; routes before mount)
if FRONTEND_DIR.exists():
    @app.get("/")
    def home():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/app")
    def app_page():
        return FileResponse(FRONTEND_DIR / "app.html")

    @app.get("/signin")
    def signin():
        return FileResponse(FRONTEND_DIR / "signin.html")

    @app.get("/request-demo")
    def request_demo():
        return FileResponse(FRONTEND_DIR / "request-demo.html")

    @app.get("/about")
    def about():
        return FileResponse(FRONTEND_DIR / "about.html")

    @app.get("/contact")
    def contact():
        return FileResponse(FRONTEND_DIR / "contact.html")

    @app.get("/faq")
    def faq():
        return FileResponse(FRONTEND_DIR / "faq.html")

    @app.get("/privacy")
    def privacy():
        return FileResponse(FRONTEND_DIR / "privacy.html")

    @app.get("/terms")
    def terms():
        return FileResponse(FRONTEND_DIR / "terms.html")

    @app.get("/style.css")
    def style_css():
        return FileResponse(FRONTEND_DIR / "style.css", media_type="text/css")

    @app.get("/app.js")
    def app_js():
        return FileResponse(FRONTEND_DIR / "app.js", media_type="application/javascript")

    if IMAGES_DIR.exists():
        app.mount("/images", StaticFiles(directory=str(IMAGES_DIR), html=True), name="images")

    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
