<img width="1898" height="867" alt="image" src="https://github.com/user-attachments/assets/e4930294-0dad-4fba-8818-a823576ee183" /># FlocCare — Wound Band-Aid (Full-Stack Prototype)

Upload an image of an arm with a wound; the app detects the wound and overlays a realistic band-aid. Backend: Python + FastAPI + OpenCV. Frontend: multipage site (Home, Try it, About, Contact) with a professional, colorful design.

---

## Project structure

```
FlocCare/
  backend/           # FastAPI app + CV logic
    main.py           # API: /process, /health; serves pages at /, /app, /about, /contact
    cv_processor.py   # Wound detection + band-aid overlay
    requirements.txt
  frontend/           # Multipage site
    index.html        # Home (landing)
    app.html          # Try it (upload + result)
    about.html
    contact.html
    style.css
    app.js            # Used on app.html only
  uploads/
  outputs/
  README.md
```

---

#project preview
<img width="1894" height="809" alt="image" src="https://github.com/user-attachments/assets/dc9b5544-e49f-47bf-8c2b-1d684239032d" />
<img width="1901" height="862" alt="image" src="https://github.com/user-attachments/assets/2e46c032-e6e5-471e-ac46-0c78ead75aa8" />
<img width="1892" height="866" alt="image" src="https://github.com/user-attachments/assets/f475cb21-c0fc-4c13-b3e4-940656591e91" />
<img width="1898" height="867" alt="image" src="https://github.com/user-attachments/assets/cfd561c4-f303-41ae-bc5c-bb3e2eadd986" />



## Run steps

### 1. Backend (from project root)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**If you see `module 'cv2' has no attribute 'imread'`:** The wrong PyPI package is installed. Use the same Python that runs uvicorn and run:

```bash
pip uninstall cv2 -y
pip install opencv-python-headless
```

Then restart the server. If you use a virtual environment, run the above inside it.

### 2. Open in browser

- **http://127.0.0.1:8000** — Home (landing)
- **http://127.0.0.1:8000/app** — Try it (upload + band-aid result)
- **http://127.0.0.1:8000/about** — About
- **http://127.0.0.1:8000/contact** — Contact

To go live (e.g. on a VPS), run the same uvicorn command with your server’s IP or use a process manager (systemd, supervisor) and put Nginx/Caddy in front for HTTPS.

---

## Backend–frontend connection

- **One server:** FastAPI serves both HTML and the API. Opening `http://127.0.0.1:8000/app` uses the same origin, so the form posts to `POST /process` on the same host and the result image displays.
- **API URL:** The frontend uses `window.location.origin` so `/process` is called on the current host. To point at a different backend (e.g. frontend on another port), set `<body data-api-base="http://127.0.0.1:8000">` in `app.html`.

---

## API

- `GET /` — Home (index.html). `GET /app`, `GET /about`, `GET /contact` — app, about, contact pages.
- `GET /health` — Returns `{"status": "ok"}`.
- `POST /process` — Body: multipart form with `file` (image). Returns processed image as JPEG (or 400/500 with error detail).

Accepted types: `image/jpeg`, `image/png`, `image/webp`.

---

## Example test instructions

1. **Health check**

   ```bash
   curl http://127.0.0.1:8000/health
   ```

   Expected: `{"status":"ok"}`

2. **Process an image**

   ```bash
   curl -X POST -F "file=@path/to/arm_wound.jpg" http://127.0.0.1:8000/process -o result.jpg
   ```

   Open `result.jpg` to see the band-aid overlay.

3. **UI flow**

   - Open http://127.0.0.1:8000/app
   - Drop or choose an image (arm with visible wound, red/pink/brown area).
   - Wait for “Processing…” to finish; the result appears on the right.
   - Click “Download result” to save the image.

4. **No wound**

   - Use an image with no red/wound-like region; the app returns the same image unchanged (no band-aid).

5. **Error cases**
   - Upload a non-image file → 400 with message.
   - Upload an empty or corrupt file → 400.

---

## Tech summary

- **Backend:** FastAPI, OpenCV (HSV wound mask, contours, minAreaRect), alpha-blended band-aid with soft edges, light shadow, and slight blur.
- **Frontend:** Multipage (Home, Try it, About, Contact); professional layout with gradient hero, feature cards, and sticky nav; upload/result on /app.

Prototype only — not for clinical use.
