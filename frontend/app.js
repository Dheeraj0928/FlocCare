(function () {
  var apiBase = window.location.origin;
  if (document.body) {
    var base = document.body.getAttribute("data-api-base");
    if (base && base.trim()) apiBase = base.trim().replace(/\/$/, "");
  }
  const PROCESS_URL = apiBase + "/process";
  const DEBUG = window.location.search.indexOf("debug") !== -1;
  const fileInput = document.getElementById("fileInput");
  const uploadBtn = document.getElementById("uploadBtn");
  const uploadZone = document.getElementById("uploadZone");
  const fileChosen = document.getElementById("fileChosen");
  const fileName = document.getElementById("fileName");
  const uploadPlaceholder = document.getElementById("uploadPlaceholder");
  const previewImg = document.getElementById("previewImg");
  const resultPlaceholder = document.getElementById("resultPlaceholder");
  const resultImg = document.getElementById("resultImg");
  const loading = document.getElementById("loading");
  const resultActions = document.getElementById("resultActions");
  const downloadBtn = document.getElementById("downloadBtn");
  const errorEl = document.getElementById("error");
  const resultStatus = document.getElementById("resultStatus");

  var lastResultUrl = null;

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.hidden = false;
  }

  function hideError() {
    errorEl.hidden = true;
  }

  resultImg.onerror = function () {
    showError(
      "Result image failed to load. The server may have returned invalid data."
    );
  };

  async function processFile(file) {
    if (!file) return;
    hideError();
    fileName.textContent = file.name;
    fileChosen.hidden = false;
    uploadPlaceholder.hidden = true;
    previewImg.hidden = false;
    previewImg.src = URL.createObjectURL(file);

    resultImg.hidden = true;
    resultImg.style.display = "none";
    resultPlaceholder.hidden = false;
    resultActions.hidden = true;
    if (resultStatus) resultStatus.hidden = true;

    loading.hidden = false;
    loading.style.display = "";
    if (lastResultUrl) {
      URL.revokeObjectURL(lastResultUrl);
      lastResultUrl = null;
    }

    var formData = new FormData();
    formData.append("file", file);

    if (DEBUG) console.log("[floccare] Upload started:", file.name);

    try {
      const response = await fetch(PROCESS_URL, {
        method: "POST",
        body: formData
      });

      if (DEBUG) console.log("[floccare] Response received, status:", response.status);

      if (!response.ok) {
        var detail = "";
        try {
          var j = await response.json();
          detail = j && j.detail;
          if (Array.isArray(detail))
            detail = detail.map(function (x) { return x.msg || x; }).join("; ");
        } catch (_) {}
        throw new Error(detail || response.statusText);
      }

      const woundDetected = response.headers.get("X-Wound-Detected");
      if (DEBUG) console.log("[floccare] Header X-Wound-Detected:", woundDetected);

      const blob = await response.blob();
      if (DEBUG) console.log("[floccare] Blob size:", blob.size);

      if (!blob || blob.size === 0) throw new Error("Server returned empty image.");

      const url = URL.createObjectURL(blob);
      lastResultUrl = url;
      downloadBtn.href = url;
      downloadBtn.download = "floccare-result.jpg";

      resultPlaceholder.hidden = true;
      resultImg.removeAttribute("hidden");
      resultImg.style.display = "block";
      resultImg.style.visibility = "hidden";
      resultImg.style.maxWidth = "100%";
      resultImg.style.maxHeight = "320px";
      resultImg.style.objectFit = "contain";

      if (resultStatus) {
        resultStatus.hidden = false;
        if (woundDetected === "true") {
          resultStatus.innerText = "Wound detected — bandage applied.";
          resultStatus.className = "result-status result-status--success";
        } else {
          resultStatus.innerText = "Bandage applied (fallback mode).";
          resultStatus.className = "result-status result-status--info";
        }
      }

      resultImg.onload = function () {
        loading.style.display = "none";
        loading.hidden = true;
        loading.setAttribute("hidden", "");
        resultImg.style.visibility = "visible";
        resultImg.hidden = false;
        resultActions.hidden = false;
        resultImg.onload = null;
        if (DEBUG) console.log("[floccare] Image loaded");
      };

      resultImg.onerror = function () {
        loading.style.display = "none";
        loading.hidden = true;
        loading.setAttribute("hidden", "");
        showError("Result image failed to load.");
        resultImg.onerror = null;
      };

      resultImg.src = url;
    } catch (err) {
      loading.style.display = "none";
      loading.hidden = true;
      showError(err.message || "Processing failed.");
    }
  }

  uploadBtn.addEventListener("click", function (e) {
    e.stopPropagation();
    fileInput.click();
  });

  uploadZone.addEventListener("click", function () {
    fileInput.click();
  });

  uploadZone.addEventListener("dragover", function (e) {
    e.preventDefault();
    uploadZone.classList.add("drag-over");
  });

  uploadZone.addEventListener("dragleave", function () {
    uploadZone.classList.remove("drag-over");
  });

  uploadZone.addEventListener("drop", function (e) {
    e.preventDefault();
    uploadZone.classList.remove("drag-over");
    var file = e.dataTransfer && e.dataTransfer.files[0];
    if (file && file.type.startsWith("image/")) processFile(file);
  });

  fileInput.addEventListener("change", function () {
    var file = fileInput.files[0];
    processFile(file);
  });
})();
