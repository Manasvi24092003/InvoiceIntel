const uploadForm = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const statusEl = document.getElementById("status");
const resultCard = document.getElementById("resultCard");
const fieldsTable = document.getElementById("fieldsTable");
const itemsTable = document.getElementById("itemsTable");
const pushBtn = document.getElementById("pushBtn");
const rawText = document.getElementById("rawText");
const pushResult = document.getElementById("pushResult");

let latestInvoice = null;

function setStatus(msg) {
  statusEl.textContent = msg || "";
}

function renderFields(inv) {
  const rows = [
    ["ID", inv.id],
    ["Source Filename", inv.source_filename],
    ["Vendor", inv.vendor || ""],
    ["Invoice Number", inv.invoice_number || ""],
    ["Invoice Date (ISO)", inv.invoice_date_iso || ""],
    ["Total", inv.total != null ? inv.total : ""],
    ["Currency", inv.currency || ""],
    ["OCR Used", inv.ocr_used ? "Yes" : "No"],
    ["Method", inv.meta?.method || ""],
  ];
  fieldsTable.innerHTML = `
    <thead><tr><th>Field</th><th>Value</th></tr></thead>
    <tbody>
      ${rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join("")}
    </tbody>
  `;
}

function renderItems(inv) {
  const items = inv.line_items || [];
  itemsTable.innerHTML = `
    <thead>
      <tr><th>#</th><th>Description</th><th>Qty</th><th>Unit Price</th><th>Line Total</th></tr>
    </thead>
    <tbody>
      ${items.map((it, i) => `
        <tr>
          <td>${i+1}</td>
          <td>${it.description || ""}</td>
          <td>${it.quantity ?? ""}</td>
          <td>${it.unit_price ?? ""}</td>
          <td>${it.line_total ?? ""}</td>
        </tr>
      `).join("")}
    </tbody>
  `;
}

uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = fileInput.files[0];
  if (!file) return;

  setStatus("Uploading and extracting...");
  pushResult.textContent = "";
  resultCard.style.display = "none";

  const form = new FormData();
  form.append("file", file);

  try {
    const res = await fetch("/invoices", { method: "POST", body: form });
    if (!res.ok) throw new Error("Upload failed");
    const data = await res.json();
    latestInvoice = data;
    renderFields(data);
    renderItems(data);
    rawText.textContent = data.raw_text_preview || "";
    resultCard.style.display = "block";
    setStatus("Extraction complete.");
  } catch (err) {
    console.error(err);
    setStatus("Error: " + err.message);
  }
});

pushBtn.addEventListener("click", async () => {
  if (!latestInvoice) return;
  pushResult.textContent = "Posting…";
  try {
    const res = await fetch("/accounting/entries", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(latestInvoice)
    });
    const data = await res.json();
    pushResult.textContent = `Posted (entry_id: ${data.entry_id})`;
  } catch (e) {
    pushResult.textContent = "Failed to post.";
  }
});
