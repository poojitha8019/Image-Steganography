const modeButtons = document.querySelectorAll(".mode-button");
const encodePanel = document.querySelector("#encode-panel");
const decodePanel = document.querySelector("#decode-panel");
const encodeForm = document.querySelector("#encode-form");
const decodeForm = document.querySelector("#decode-form");
const messageInput = document.querySelector("#message");
const charCount = document.querySelector("#char-count");
const decodeResult = document.querySelector("#decode-result");
const decodedMessage = document.querySelector("#decoded-message");

function setMode(mode) {
  const isEncode = mode === "encode";
  encodePanel.hidden = !isEncode;
  encodePanel.classList.toggle("hidden", !isEncode);
  decodePanel.hidden = isEncode;
  decodePanel.classList.toggle("hidden", isEncode);
  modeButtons.forEach((button) => {
    const active = button.dataset.mode === mode;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
  });
}

modeButtons.forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});

messageInput.addEventListener("input", () => {
  charCount.textContent = `${messageInput.value.length.toLocaleString()} characters`;
});

function showStatus(element, message, type) {
  element.textContent = message;
  element.className = `status-message visible ${type}`;
}

function clearStatus(element) {
  element.textContent = "";
  element.className = "status-message";
}

function setBusy(form, busy, label) {
  const button = form.querySelector('button[type="submit"]');
  button.disabled = busy;
  button.querySelector("span").textContent = busy ? label : button.dataset.label;
}

document.querySelectorAll(".primary-button").forEach((button) => {
  button.dataset.label = button.querySelector("span").textContent;
});

async function readError(response) {
  try {
    const body = await response.json();
    return body.error || "Something went wrong. Please try again.";
  } catch {
    return "Something went wrong. Please try again.";
  }
}

encodeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.querySelector("#encode-status");
  clearStatus(status);
  setBusy(encodeForm, true, "Encoding…");
  try {
    const response = await fetch("/encode", { method: "POST", body: new FormData(encodeForm) });
    if (!response.ok) {
      showStatus(status, await readError(response), "error");
      return;
    }
    const imageBlob = await response.blob();
    const downloadUrl = URL.createObjectURL(imageBlob);
    const link = document.createElement("a");
    link.href = downloadUrl;
    link.download = "encoded.png";
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000);
    showStatus(status, "Your encoded image is ready and has been downloaded.", "success");
  } catch {
    showStatus(status, "Could not reach the server. Check your connection and try again.", "error");
  } finally {
    setBusy(encodeForm, false);
  }
});

decodeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.querySelector("#decode-status");
  clearStatus(status);
  decodeResult.classList.add("hidden");
  setBusy(decodeForm, true, "Looking…");
  try {
    const response = await fetch("/decode", { method: "POST", body: new FormData(decodeForm) });
    if (!response.ok) {
      showStatus(status, await readError(response), "error");
      return;
    }
    const body = await response.json();
    decodedMessage.textContent = body.message;
    decodeResult.classList.remove("hidden");
    showStatus(status, "The hidden message was found.", "success");
  } catch {
    showStatus(status, "Could not reach the server. Check your connection and try again.", "error");
  } finally {
    setBusy(decodeForm, false);
  }
});

document.querySelector("#copy-message").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  try {
    await navigator.clipboard.writeText(decodedMessage.textContent);
    button.textContent = "Copied!";
  } catch {
    button.textContent = "Copy unavailable";
  }
  window.setTimeout(() => { button.innerHTML = 'Copy message <span aria-hidden="true">⧉</span>'; }, 1600);
});

function showSelectedFile(input, label, dropzone) {
  const file = input.files[0];
  label.textContent = file ? file.name : "";
  label.classList.toggle("visible", Boolean(file));
  dropzone.classList.remove("drag-over");
}

document.querySelectorAll(".dropzone").forEach((dropzone) => {
  const input = dropzone.querySelector("input[type=file]");
  const label = dropzone.querySelector(".selected-file");
  input.addEventListener("change", () => showSelectedFile(input, label, dropzone));
  ["dragenter", "dragover"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("drag-over");
    });
  });
  ["dragleave", "drop"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("drag-over");
    });
  });
  dropzone.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];
    if (!file) return;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    showSelectedFile(input, label, dropzone);
  });
});

setMode("encode");
