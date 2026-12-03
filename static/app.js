const form = document.getElementById("settings-form");
const generateButton = document.getElementById("generate");
const image = document.getElementById("qr-image");
const placeholder = document.getElementById("placeholder");
const errorBox = document.getElementById("error");
const statusText = document.getElementById("status");
const versionsText = document.getElementById("versions");
const downloadPngLink = document.getElementById("download");
const downloadSvgLink = document.getElementById("download-svg");
const scaleSelector = document.getElementById("scale_factor");
const dimensionsOutput = document.getElementById("png_dimensions");
let currentSvgUrl = null;
let currentPngUrl = null;

for (const id of ["near_dark", "near_light", "far_dark", "far_light"]) {
  const slider = document.getElementById(id);
  const output = document.getElementById(`${id}_value`);
  const update = () => output.value = Number(slider.value).toFixed(2);
  slider.addEventListener("input", update);
  update();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;

  const settings = {
    sector_size: Number(document.getElementById("sector_size").value),
    scale_factor: Number(scaleSelector.value),
    near_data: document.getElementById("near_data").value,
    far_data: document.getElementById("far_data").value,
    near_ec: Number(document.getElementById("near_ec").value),
    far_ec: Number(document.getElementById("far_ec").value),
    near_dark: Number(document.getElementById("near_dark").value),
    near_light: Number(document.getElementById("near_light").value),
    far_dark: Number(document.getElementById("far_dark").value),
    far_light: Number(document.getElementById("far_light").value),
  };

  if (!Number.isInteger(settings.sector_size) || settings.sector_size < 1 || settings.sector_size % 2 === 0) {
    errorBox.textContent = "Sector pixel size must be a positive odd integer (for example, 5).";
    errorBox.hidden = false;
    return;
  }

  generateButton.disabled = true;
  generateButton.firstChild.textContent = "Generating…";
  statusText.textContent = "Generating QR code…";

  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    });

    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "QR generation failed.");

    // Use the native-resolution vector SVG for the preview.
    const svgBlob = new Blob([result.svg], { type: "image/svg+xml;charset=utf-8" });
    const pngBlob = await (await fetch(`data:image/png;base64,${result.png}`)).blob();
    const newSvgUrl = URL.createObjectURL(svgBlob);
    const newPngUrl = URL.createObjectURL(pngBlob);

    if (currentSvgUrl) URL.revokeObjectURL(currentSvgUrl);
    if (currentPngUrl) URL.revokeObjectURL(currentPngUrl);
    currentSvgUrl = newSvgUrl;
    currentPngUrl = newPngUrl;

    image.src = currentSvgUrl;
    image.hidden = false;
    placeholder.hidden = true;

    downloadSvgLink.href = currentSvgUrl;
    downloadPngLink.href = currentPngUrl;
    for (const link of [downloadSvgLink, downloadPngLink]) {
      link.classList.remove("disabled");
      link.setAttribute("aria-disabled", "false");
    }

    dimensionsOutput.value = `${result.png_dimensions.width.toLocaleString()} × ${result.png_dimensions.height.toLocaleString()} px`;

    const { near_version, far_version, final_version } = result.versions;
    versionsText.textContent = `Near-view QR version: ${near_version} · Far-view QR version: ${far_version} · Shared final version: ${final_version}`;
    statusText.textContent = "QR code generated successfully.";
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.hidden = false;
    statusText.textContent = "Generation failed. The previous image is unchanged.";
  } finally {
    generateButton.disabled = false;
    generateButton.firstChild.textContent = "Regenerate ";
  }
});

// Regenerate the PNG when the output scale changes. The SVG preview remains
// visually unchanged because it is generated at native vector resolution.
scaleSelector.addEventListener("change", () => form.requestSubmit());

// Generate the default QR code on the first page load.
form.requestSubmit();
