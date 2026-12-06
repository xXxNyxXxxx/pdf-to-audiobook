document.addEventListener("DOMContentLoaded", () => {
  const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
  const themeToggle = document.getElementById("theme-toggle");
  const inspectForm = document.getElementById("inspect-form");
  const inspectBtn = document.getElementById("inspect-btn");
  const statusBanner = document.getElementById("status-banner");
  const previewCard = document.getElementById("preview-card");
  const extractedText = document.getElementById("extracted-text");
  const charCountPill = document.getElementById("char-count-pill");
  const voiceSelect = document.getElementById("voice-select");
  const synthesizeBtn = document.getElementById("synthesize-btn");
  const playerCard = document.getElementById("player-card");
  const audioPlayer = document.getElementById("audio-player");
  const downloadLink = document.getElementById("download-link");
  const quotaBadge = document.getElementById("quota-badge");

  // Theme initialization
  const savedTheme = localStorage.getItem("theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  themeToggle.textContent = savedTheme === "dark" ? "Light Mode" : "Dark Mode";

  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    themeToggle.textContent = next === "dark" ? "Light Mode" : "Dark Mode";
  });

  function showStatus(message, type = "info") {
    statusBanner.textContent = message;
    statusBanner.className = `alert alert-${type}`;
  }

  function clearStatus() {
    statusBanner.className = "alert hidden";
  }

  function updateCharCount() {
    const count = extractedText.value.length;
    charCountPill.textContent = `${count.toLocaleString()} characters`;
  }

  extractedText.addEventListener("input", updateCharCount);

  // Step 1: Upload & Inspect PDF
  inspectForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearStatus();
    playerCard.classList.add("hidden");

    const formData = new FormData(inspectForm);
    inspectBtn.disabled = true;
    inspectBtn.textContent = "Extracting text...";

    try {
      const res = await fetch("/inspect", {
        method: "POST",
        headers: { "X-CSRFToken": csrfToken },
        body: formData,
      });
      const data = await res.json();

      if (!res.ok) {
        showStatus(data.error || "Failed to extract PDF text.", "error");
        return;
      }

      extractedText.value = data.text;
      updateCharCount();
      previewCard.classList.remove("hidden");
      showStatus(
        `Extracted pages ${data.start_page}–${data.end_page} of ${data.total_pages} from "${data.filename}".`,
        "info"
      );
    } catch (err) {
      showStatus("Network error while uploading PDF.", "error");
    } finally {
      inspectBtn.disabled = false;
      inspectBtn.textContent = "Extract & Preview Text";
    }
  });

  // Step 2: Synthesize Audio
  synthesizeBtn.addEventListener("click", async () => {
    clearStatus();
    const text = extractedText.value.trim();
    if (!text) {
      showStatus("Please provide text to convert.", "error");
      return;
    }

    synthesizeBtn.disabled = true;
    synthesizeBtn.textContent = "Generating Audiobook...";

    try {
      const res = await fetch("/synthesize", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({
          text,
          voice_id: voiceSelect.value,
        }),
      });
      const data = await res.json();

      if (!res.ok) {
        showStatus(data.error || "Audio synthesis failed.", "error");
        return;
      }

      audioPlayer.src = data.audio_url;
      downloadLink.href = data.download_url;
      downloadLink.setAttribute("download", data.filename);
      playerCard.classList.remove("hidden");

      if (quotaBadge && data.remaining_quota !== null) {
        quotaBadge.innerHTML = `Remaining Quota: <strong>${Number(data.remaining_quota).toLocaleString()}</strong> chars`;
      }

      showStatus("Audiobook generated successfully!", "info");
    } catch (err) {
      showStatus("Network error during audio generation.", "error");
    } finally {
      synthesizeBtn.disabled = false;
      synthesizeBtn.textContent = "Generate Audiobook";
    }
  });
});