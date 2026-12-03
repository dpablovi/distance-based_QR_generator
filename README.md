# Layered QR generator website

A small local Flask website based on `qr_tool_V02.py`.

## Requirements

- Python 3.9+
- The packages listed in `requirements.txt`

## Run it

Open a terminal in this folder and run:

### Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

The page generates the default QR code automatically on startup. Change the fields on the left and press **Regenerate** to update it. Use **Download PNG** to save the current result.

## Notes

- The original script's default values have been retained: sector size `5`, near data `You are too close`, far data `You are too far`, near EC `1` (L), far EC `2` (H), near dark/light `0`/`0.8`, and far dark/light `0`/`1`.
- Error-correction values preserve the mapping in the original script: `0=M`, `1=L`, `2=H`, `3=Q`.
- Sector size is validated as a positive odd integer.
- The hard-coded Windows `sys.path` addition from the original script is intentionally omitted; install dependencies in the active Python environment instead.
- This is intended to run locally on your computer. The generated image is created by the Python server and is not uploaded to a third-party service.


## Deploy publicly on Render (free)

1. Push the contents of this folder to a GitHub repository (a private repository is fine).
2. In Render, choose **New → Web Service** and connect that repository.
3. Set **Language** to `Python 3`, **Build Command** to `pip install -r requirements.txt`, and **Start Command** to `gunicorn app:app --bind 0.0.0.0:$PORT`.
4. Select the **Free** instance type and deploy. Render will provide an `https://<service-name>.onrender.com` address.

Free Render web services sleep after 15 minutes without inbound traffic and typically take about a minute to wake on the next visit. Their filesystem is ephemeral; this app does not need persistent storage because generated QR images are returned directly to the browser.
