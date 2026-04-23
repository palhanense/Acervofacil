const uploadForm = document.getElementById("uploadForm");
const filesInput = document.getElementById("filesInput");
const dropzone = document.getElementById("dropzone");
const fileList = document.getElementById("fileList");
const submitButton = document.getElementById("submitButton");
const statusLine = document.getElementById("statusLine");
const includeDuplicatesInput = document.getElementById("includeDuplicates");

const resultPanel = document.getElementById("resultPanel");
const tableBody = document.getElementById("resultsTableBody");
const downloadLink = document.getElementById("downloadLink");
const warningBlocks = document.getElementById("warningBlocks");
const outputMode = document.getElementById("outputMode");
const resultBadge = document.getElementById("resultBadge");
const tableShell = document.getElementById("tableShell");
const emptyState = document.getElementById("emptyState");

const kpiProcessed = document.getElementById("kpiProcessed");
const kpiUnique = document.getElementById("kpiUnique");
const kpiFailed = document.getElementById("kpiFailed");
const kpiIgnored = document.getElementById("kpiIgnored");

function setStatus(message, isError = false) {
  statusLine.textContent = message;
  statusLine.classList.toggle("error", isError);
}

function renderSelectedFiles(files) {
  fileList.textContent = "";

  if (files.length === 0) {
    fileList.classList.add("empty");
    fileList.textContent = "Nenhum arquivo selecionado.";
    return;
  }

  fileList.classList.remove("empty");

  files.forEach((file) => {
    const item = document.createElement("div");
    item.className = "file-item";
    item.textContent = file.name;
    fileList.appendChild(item);
  });
}

function attachWarnings(title, items, isError = false) {
  if (!items || items.length === 0) {
    return;
  }

  const box = document.createElement("section");
  box.className = "warn-box";
  if (isError) {
    box.classList.add("error");
  }

  const heading = document.createElement("h3");
  heading.textContent = title;
  box.appendChild(heading);

  const list = document.createElement("ul");
  items.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    list.appendChild(li);
  });

  box.appendChild(list);
  warningBlocks.appendChild(box);
}

function renderResults(payload) {
  const summary = payload.summary || {};
  const fileRows = Array.isArray(payload.files) ? payload.files : [];

  tableBody.textContent = "";
  warningBlocks.textContent = "";

  const orderedRows = [...fileRows].sort((a, b) => {
    const countA = Number(a.count || 0);
    const countB = Number(b.count || 0);
    return countB - countA;
  });

  orderedRows.forEach((entry) => {
    const row = document.createElement("tr");

    const colName = document.createElement("td");
    colName.textContent = String(entry.filename || "(sem_nome)");

    const colCount = document.createElement("td");
    colCount.textContent = String(entry.count || 0);

    const colDuplicate = document.createElement("td");
    colDuplicate.textContent = String(entry.duplicates || 0);

    row.appendChild(colName);
    row.appendChild(colCount);
    row.appendChild(colDuplicate);
    tableBody.appendChild(row);
  });

  if (orderedRows.length > 0) {
    tableShell.classList.remove("hidden");
    emptyState.classList.add("hidden");
  } else {
    tableShell.classList.add("hidden");
    emptyState.classList.remove("hidden");
  }

  kpiProcessed.textContent = String(summary.processed_files ?? 0);
  kpiUnique.textContent = String(summary.unique_processes ?? 0);
  kpiFailed.textContent = String(summary.failed_files ?? 0);
  kpiIgnored.textContent = String(summary.ignored_files ?? 0);

  const includeDuplicates = Boolean(summary.include_duplicates_in_output);
  const duplicateTotal = Number(summary.duplicate_processes ?? 0);
  const outputCount = Number(summary.output_processes ?? 0);
  outputMode.textContent = includeDuplicates
    ? `Resumo geral: unicos ${summary.unique_processes ?? 0} | duplicados ${duplicateTotal}. Arquivo final com duplicados: ${outputCount} linhas.`
    : `Resumo geral: unicos ${summary.unique_processes ?? 0} | duplicados ${duplicateTotal}. Arquivo final sem duplicados: ${outputCount} linhas.`;

  if (payload.download_url) {
    downloadLink.href = payload.download_url;
    downloadLink.classList.remove("disabled");
    downloadLink.removeAttribute("aria-disabled");
  }
  if (payload.output_filename) {
    downloadLink.setAttribute("download", payload.output_filename);
  }

  resultBadge.textContent = `Atualizado: ${summary.processed_files ?? 0} arquivo(s)`;

  attachWarnings("Arquivos com falha", payload.failed_files, true);
  attachWarnings(
    "Arquivos ignorados (extensao nao suportada)",
    payload.ignored_files,
    false,
  );
  resultPanel.classList.remove("hidden");
}

async function sendFiles(files, includeDuplicates) {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append("files", file);
  });
  formData.append("include_duplicates", String(includeDuplicates));

  const response = await fetch("/api/extrair", {
    method: "POST",
    body: formData,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = { message: "Falha ao interpretar resposta do servidor." };
  }

  if (!response.ok) {
    const message = payload.message || "Erro no processamento.";
    setStatus(message, true);
    resultBadge.textContent = "Processamento com pendencias";

    if (payload.summary || payload.files) {
      renderResults(payload);
    }
    return;
  }

  renderResults(payload);
  resultBadge.textContent = "Relatorio pronto";
  setStatus(
    "Processamento concluido. Confira o relatorio, incluindo o total de duplicados.",
  );
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const files = Array.from(filesInput.files || []);
  const includeDuplicates = Boolean(includeDuplicatesInput.checked);
  if (files.length === 0) {
    setStatus("Selecione ao menos um arquivo para continuar.", true);
    return;
  }

  submitButton.disabled = true;
  const originalText = submitButton.textContent;
  submitButton.textContent = "Processando...";
  setStatus("Processando arquivos. Aguarde...");
  resultBadge.textContent = "Processando...";
  downloadLink.classList.add("disabled");
  downloadLink.setAttribute("aria-disabled", "true");
  downloadLink.href = "#";
  downloadLink.removeAttribute("download");

  try {
    await sendFiles(files, includeDuplicates);
  } catch {
    setStatus("Erro inesperado de comunicacao com o servidor.", true);
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = originalText;
  }
});

filesInput.addEventListener("change", () => {
  renderSelectedFiles(Array.from(filesInput.files || []));
  setStatus("");
});

["dragenter", "dragover"].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    dropzone.classList.add("drag-active");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    dropzone.classList.remove("drag-active");
  });
});

dropzone.addEventListener("drop", (event) => {
  const droppedFiles = event.dataTransfer ? Array.from(event.dataTransfer.files) : [];
  if (droppedFiles.length === 0) {
    return;
  }

  const transfer = new DataTransfer();
  droppedFiles.forEach((file) => transfer.items.add(file));
  filesInput.files = transfer.files;
  renderSelectedFiles(droppedFiles);
  setStatus("");
});

renderSelectedFiles([]);
tableShell.classList.add("hidden");
emptyState.classList.remove("hidden");
