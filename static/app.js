const form = document.getElementById("settings-form");
const generateButton = document.getElementById("generate");
const image = document.getElementById("qr-image");
const placeholder = document.getElementById("placeholder");
const errorBox = document.getElementById("error");
const statusText = document.getElementById("status");
const versionsText = document.getElementById("versions");
const downloadLink = document.getElementById("download");
let currentImageUrl = null;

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

    if (!response.ok) {
      const problem = await response.json();
      throw new Error(problem.error || "QR generation failed.");
    }

    const blob = await response.blob();
    const newUrl = URL.createObjectURL(blob);
    if (currentImageUrl) URL.revokeObjectURL(currentImageUrl);
    currentImageUrl = newUrl;

    image.src = newUrl;
    image.hidden = false;
    placeholder.hidden = true;
    downloadLink.href = newUrl;
    downloadLink.classList.remove("disabled");
    downloadLink.setAttribute("aria-disabled", "false");

    const nearVersion = response.headers.get("X-Near-Version");
    const farVersion = response.headers.get("X-Far-Version");
    const finalVersion = response.headers.get("X-Final-Version");
    versionsText.textContent = `Near-view QR version: ${nearVersion} · Far-view QR version: ${farVersion} · Shared final version: ${finalVersion}`;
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

// Generate the default QR code on the first page load.
form.requestSubmit();
