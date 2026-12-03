from io import BytesIO

import numpy as np
from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image, ImageOps
import qrcode
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H

app = Flask(__name__)

ERROR_CORRECTION = {
    0: ERROR_CORRECT_M,
    1: ERROR_CORRECT_L,
    2: ERROR_CORRECT_H,
    3: ERROR_CORRECT_Q,
}


def make_qr_image(settings):
    sector_size = int(settings["sector_size"])
    if sector_size < 1 or sector_size % 2 == 0:
        raise ValueError("Sector pixel size must be a positive odd integer.")

    near_data = str(settings["near_data"])
    far_data = str(settings["far_data"])
    near_ec = int(settings["near_ec"])
    far_ec = int(settings["far_ec"])

    if near_ec not in ERROR_CORRECTION or far_ec not in ERROR_CORRECTION:
        raise ValueError("Invalid error-correction level.")

    near_dark = round(float(settings["near_dark"]) * 255)
    near_light = round(float(settings["near_light"]) * 255)
    far_dark = round(float(settings["far_dark"]) * 255)
    far_light = round(float(settings["far_light"]) * 255)

    for value in (near_dark, near_light, far_dark, far_light):
        if not 0 <= value <= 255:
            raise ValueError("Lightness values must be between 0 and 1.")

    # First determine the shared QR version, so both codes have identical dimensions.
    near_probe = qrcode.QRCode(
        box_size=sector_size, border=0,
        error_correction=ERROR_CORRECTION[near_ec],
    )
    near_probe.add_data(near_data)
    near_probe.make(fit=True)

    far_probe = qrcode.QRCode(
        box_size=sector_size, border=0,
        error_correction=ERROR_CORRECTION[far_ec],
    )
    far_probe.add_data(far_data)
    far_probe.make(fit=True)

    shared_version = max(near_probe.version, far_probe.version)

    near_qr = qrcode.QRCode(
        version=shared_version, box_size=sector_size, border=0,
        error_correction=ERROR_CORRECTION[near_ec],
    )
    near_qr.add_data(near_data)
    near_qr.make(fit=False)

    far_qr = qrcode.QRCode(
        version=shared_version, box_size=sector_size, border=0,
        error_correction=ERROR_CORRECTION[far_ec],
    )
    far_qr.add_data(far_data)
    far_qr.make(fit=False)

    near_dark_color = (near_dark,) * 3
    near_light_color = (near_light,) * 3
    far_dark_color = (far_dark,) * 3
    far_light_color = (far_light,) * 3

    near_img = near_qr.make_image(
        fill_color=near_dark_color, back_color=near_light_color
    )
    near_img = np.array(near_img.convert("RGBA"))

    # Keep only the central pixel of each sector in the near-distance layer.
    sparse_near = np.zeros_like(near_img)
    offset = sector_size // 2
    sparse_near[offset::sector_size, offset::sector_size] = (
        near_img[offset::sector_size, offset::sector_size]
    )
    near_img = Image.fromarray(sparse_near)

    far_img = far_qr.make_image(
        fill_color=far_dark_color, back_color=far_light_color
    )

    result = Image.alpha_composite(far_img.convert("RGBA"), near_img.convert("RGBA"))
    result_margin = ImageOps.expand(
        result, border=sector_size * 3, fill=far_light_color
    )

    scale = 4
    upscaled = result_margin.resize(
        (result_margin.width * scale, result_margin.height * scale),
        resample=Image.Resampling.NEAREST,
    )

    output = BytesIO()
    upscaled.save(output, format="PNG")
    output.seek(0)
    return output, {
        "near_version": near_probe.version,
        "far_version": far_probe.version,
        "final_version": shared_version,
    }


DEFAULTS = {
    "sector_size": 5,
    "near_data": "You are too close",
    "far_data": "You are too far",
    "near_ec": 1,
    "far_ec": 2,
    "near_dark": 0.0,
    "near_light": 0.8,
    "far_dark": 0.0,
    "far_light": 1.0,
}


@app.get("/")
def index():
    return render_template("index.html", defaults=DEFAULTS)


@app.post("/generate")
def generate():
    try:
        settings = request.get_json(force=True)
        image, versions = make_qr_image(settings)
        response = send_file(
            image, mimetype="image/png", download_name="out_qr.png"
        )
        response.headers["X-Near-Version"] = str(versions["near_version"])
        response.headers["X-Far-Version"] = str(versions["far_version"])
        response.headers["X-Final-Version"] = str(versions["final_version"])
        return response
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
