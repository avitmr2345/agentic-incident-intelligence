const investigateButton = document.getElementById("investigateButton");

const uploadButton = document.getElementById("uploadButton");

investigateButton.addEventListener("click", investigateIncident);

uploadButton.addEventListener("click", uploadDocument);

async function investigateIncident() {
  const question = document.getElementById("question").value.trim();

  const status = document.getElementById("investigationStatus");

  if (!question) {
    status.textContent = "Please enter an incident to investigate.";

    return;
  }

  status.textContent = "Investigating...";

  investigateButton.disabled = true;

  try {
    const response = await fetch("/api/investigate", {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
      },

      body: JSON.stringify({
        question: question,
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Investigation failed.");
    }

    document.getElementById("answer").textContent = data.answer;

    document.getElementById("selectedPath").textContent = data.selected_path;

    document.getElementById("evidenceSources").textContent =
      data.evidence_sources.join(", ");

    renderCitations(data.citations);

    document.getElementById("resultSection").classList.remove("hidden");

    status.textContent = "Investigation completed.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    investigateButton.disabled = false;
  }
}

function renderCitations(citations) {
  const container = document.getElementById("citations");

  container.innerHTML = "";

  if (!citations || citations.length === 0) {
    container.textContent = "No citations available.";

    return;
  }

  citations.forEach((citation) => {
    const item = document.createElement("div");

    item.textContent =
      typeof citation === "string" ? citation : JSON.stringify(citation);

    container.appendChild(item);
  });
}

async function uploadDocument() {
  const fileInput = document.getElementById("documentFile");

  const adminKey = document.getElementById("adminKey").value;

  const status = document.getElementById("uploadStatus");

  if (!fileInput.files.length) {
    status.textContent = "Please select a document.";

    return;
  }

  if (!adminKey) {
    status.textContent = "Please enter the admin API key.";

    return;
  }

  const formData = new FormData();

  formData.append("file", fileInput.files[0]);

  status.textContent = "Uploading and indexing...";

  uploadButton.disabled = true;

  try {
    const response = await fetch("/api/ingest", {
      method: "POST",

      headers: {
        "x-admin-key": adminKey,
      },

      body: formData,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Document ingestion failed.");
    }

    status.textContent = `${data.message}. ` + `${data.chunks} chunks indexed.`;
  } catch (error) {
    status.textContent = error.message;
  } finally {
    uploadButton.disabled = false;
  }
}
