from base64 import b64encode
from io import BytesIO

import numpy as np
from flask import Flask, jsonify, render_template, request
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


def _svg_path_for_modules(matrix, module_size, margin, dark=True):
    """Build one compact SVG path from horizontal runs of matching QR modules."""
    commands = []
    for row_index, row in enumerate(matrix):
        col = 0
        while col < len(row):
            if bool(row[col]) != dark:
                col += 1
                continue
            start = col
            while col < len(row) and bool(row[col]) == dark:
                col += 1
            x = margin + start * module_size
            y = margin + row_index * module_size
            width = (col - start) * module_size
            commands.append(f"M{x} {y}h{width}v{module_size}h-{width}z")
    return "".join(commands)


def _svg_for_composite(near_matrix, far_matrix, sector_size, colors):
    """Vectorise the native-resolution composite (before PNG upscaling)."""
    near_dark, near_light, far_dark, far_light = colors
    module_count = len(far_matrix)
    margin = sector_size * 3
    native_size = module_count * sector_size + margin * 2

    far_dark_path = _svg_path_for_modules(
        far_matrix, sector_size, margin, dark=True
    )

    # The near layer contributes exactly one opaque pixel at the centre of
    # each sector. Include both dark and light pixels, as in the original alpha composite.
    offset = sector_size // 2
    near_dark_commands = []
    near_light_commands = []
    for row_index, row in enumerate(near_matrix):
        y = margin + row_index * sector_size + offset
        for col_index, is_dark in enumerate(row):
            x = margin + col_index * sector_size + offset
            command = f"M{x} {y}h1v1h-1z"
            (near_dark_commands if is_dark else near_light_commands).append(command)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{native_size}" height="{native_size}" viewBox="0 0 {native_size} {native_size}" shape-rendering="crispEdges">
  <rect width="100%" height="100%" fill="{far_light}"/>
  <path d="{far_dark_path}" fill="{far_dark}"/>
  <path d="{' '.join(near_light_commands)}" fill="{near_light}"/>
  <path d="{' '.join(near_dark_commands)}" fill="{near_dark}"/>
</svg>'''


def make_qr_outputs(settings):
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

    # Scale only the raster download. The SVG remains vector-based and
    # independent of this setting.
    scale_factor = int(settings.get("scale_factor", 4))
    if scale_factor not in {1, 2, 4, 8, 16}:
        raise ValueError("PNG scale factor must be one of: 1, 2, 4, 8, or 16.")

    png_dimensions = (
        result_margin.width * scale_factor,
        result_margin.height * scale_factor,
    )
    upscaled = result_margin.resize(
        png_dimensions,
        resample=Image.Resampling.NEAREST,
    )
    png_output = BytesIO()
    upscaled.save(png_output, format="PNG")
    png_output.seek(0)

    colors = (
        f"rgb({near_dark},{near_dark},{near_dark})",
        f"rgb({near_light},{near_light},{near_light})",
        f"rgb({far_dark},{far_dark},{far_dark})",
        f"rgb({far_light},{far_light},{far_light})",
    )
    svg_output = _svg_for_composite(
        near_qr.get_matrix(), far_qr.get_matrix(), sector_size, colors
    )

    versions = {
        "near_version": near_probe.version,
        "far_version": far_probe.version,
        "final_version": shared_version,
    }
    return png_output, svg_output, versions, png_dimensions


DEFAULTS = {
    "sector_size": 5,
    "scale_factor": 4,
    "near_data": "You are too close",
    "far_data": "You are too far",
    "near_ec": 1,
    "far_ec": 1,
    "near_dark": 0.0,
    "near_light": 1.0,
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
        png_output, svg_output, versions, png_dimensions = make_qr_outputs(settings)
        return jsonify({
            "png": b64encode(png_output.getvalue()).decode("ascii"),
            "svg": svg_output,
            "versions": versions,
            "png_dimensions": {
                "width": png_dimensions[0],
                "height": png_dimensions[1],
            },
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
