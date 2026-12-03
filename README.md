# Layered QR generator website

A small Flask website for generating the layered near-/far-distance QR code.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

## Deploy on Render

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`

## Output formats

- **SVG:** A true vector rendering of the composited QR at native resolution, before PNG upscaling. The SVG preserves the far QR modules, the one-pixel near-layer centres, the configured greys and the three-sector margin.
- **PNG:** The raster output can be downloaded at 1×, 2×, 4×, 8×, or 16× using nearest-neighbour interpolation. The default is 4×. The interface displays the resulting pixel dimensions and regenerates the PNG when the scale is changed.
- **SVG:** Always remains at native vector resolution and is unaffected by the PNG scale setting.
- The browser preview uses the SVG and displays it at a consistent responsive CSS size.

## Favicon

The favicon files are in `static/` and are referenced from `templates/index.html`:

- `favicon.svg` for modern browsers
- `favicon.ico` as a fallback

To use a different icon, replace these files while keeping the same filenames, or update the corresponding `<link rel="icon">` elements in the HTML template.

After changing files, commit and push them to GitHub. Render will redeploy the service if automatic deploys are enabled. If the old favicon remains visible, hard-refresh the page or clear the browser's favicon cache.
