// Default config matching the assignment spec
const DEFAULT_CONFIG = {
  "fields": [
    { "path": "full_name", "type": "string", "required": true },
    { "path": "primary_email", "from": "emails[0]", "type": "string", "required": true },
    { "path": "phone", "from": "phones[0]", "type": "string", "normalize": "E164" },
    { "path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical" }
  ],
  "include_confidence": true,
  "include_provenance": true,
  "on_missing": "null"
};

let availableFiles = [];

document.addEventListener("DOMContentLoaded", () => {
    initApp();
});

function initApp() {
    // Set default config in editor
    const editor = document.getElementById("config-editor");
    editor.value = JSON.stringify(DEFAULT_CONFIG, null, 2);
    
    // Load available files list
    loadFilesList();
    
    // Set up event listeners
    document.getElementById("btn-reset-config").addEventListener("click", () => {
        editor.value = JSON.stringify(DEFAULT_CONFIG, null, 2);
    });
    
    document.getElementById("btn-run").addEventListener("click", executePipeline);
    
    // Tabs behavior
    const tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            tabBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            
            const panes = document.querySelectorAll(".tab-pane");
            panes.forEach(pane => pane.classList.remove("active"));
            
            const targetId = btn.getAttribute("data-tab");
            document.getElementById(targetId).classList.add("active");
        });
    });
    
    // Copy clipboard behavior
    document.getElementById("btn-copy-projected").addEventListener("click", () => {
        copyToClipboard("projected-output");
    });
    document.getElementById("btn-copy-canonical").addEventListener("click", () => {
        copyToClipboard("canonical-output");
    });
}

async function loadFilesList() {
    const listContainer = document.getElementById("file-checkboxes");
    try {
        const response = await fetch("/api/files");
        if (!response.ok) throw new Error("Failed to load files list");
        
        const data = await response.json();
        availableFiles = data.files || [];
        
        if (availableFiles.length === 0) {
            listContainer.innerHTML = '<div class="loading-small">No sample files found in data/</div>';
            return;
        }
        
        listContainer.innerHTML = "";
        availableFiles.forEach(file => {
            const basename = file.split(/[\\/]/).pop();
            const label = document.createElement("label");
            label.className = "file-item";
            
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.value = file;
            checkbox.checked = true; // Checked by default
            
            label.appendChild(checkbox);
            label.appendChild(document.createTextNode(basename));
            listContainer.appendChild(label);
        });
    } catch (err) {
        listContainer.innerHTML = `<div class="loading-small" style="color:var(--error)">Error loading files: ${err.message}</div>`;
    }
}

async function executePipeline() {
    const errorBanner = document.getElementById("error-banner");
    errorBanner.classList.add("hidden");
    
    // 1. Gather selected files
    const checkboxes = document.querySelectorAll("#file-checkboxes input[type='checkbox']");
    const selectedFiles = Array.from(checkboxes).filter(cb => cb.checked).map(cb => cb.value);
    
    if (selectedFiles.length === 0) {
        showError("Please select at least one input source file.");
        return;
    }
    
    // 2. Parse and validate JSON config
    const editor = document.getElementById("config-editor");
    let configObj = null;
    try {
        configObj = JSON.parse(editor.value);
    } catch (err) {
        showError(`Invalid Config JSON format: ${err.message}`);
        return;
    }
    
    // 3. UI states (loading spinner)
    const btn = document.getElementById("btn-run");
    const btnText = btn.querySelector(".btn-text");
    const spinner = btn.querySelector(".spinner");
    
    btn.disabled = true;
    btnText.style.opacity = "0.7";
    spinner.classList.remove("hidden");
    
    try {
        const response = await fetch("/api/transform", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                files: selectedFiles,
                config: configObj
            })
        });
        
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || "Failed to transform candidate data.");
        }
        
        // 4. Render results
        renderStats(result);
        renderOutputs(result);
        renderAudit(result);
        
        // If there was a projection error, show it but render whatever succeeded
        if (result.projection_error) {
            showError(`Schema Projection Error: ${result.projection_error}`);
        }
        
    } catch (err) {
        showError(err.message);
    } finally {
        btn.disabled = false;
        btnText.style.opacity = "1";
        spinner.classList.add("hidden");
    }
}

function showError(msg) {
    const banner = document.getElementById("error-banner");
    banner.textContent = msg;
    banner.classList.remove("hidden");
    banner.scrollIntoView({ behavior: "smooth" });
}

function renderStats(result) {
    document.getElementById("stats-bar").classList.remove("hidden");
    
    const fileCount = result.file_stats ? result.file_stats.length : 0;
    const rawCount = result.file_stats ? result.file_stats.reduce((acc, f) => acc + f.count, 0) : 0;
    const mergedCount = result.canonical ? result.canonical.length : 0;
    
    document.getElementById("stat-files").textContent = fileCount;
    document.getElementById("stat-raw").textContent = rawCount;
    document.getElementById("stat-merged").textContent = mergedCount;
}

function renderOutputs(result) {
    document.getElementById("projected-output").textContent = JSON.stringify(result.projected, null, 2);
    document.getElementById("canonical-output").textContent = JSON.stringify(result.canonical, null, 2);
}

function renderAudit(result) {
    const container = document.getElementById("audit-viewer");
    if (!result.canonical || result.canonical.length === 0) {
        container.innerHTML = '<div class="empty-state">No profiles merged.</div>';
        return;
    }
    
    container.innerHTML = "";
    
    result.canonical.forEach(profile => {
        const card = document.createElement("div");
        card.className = "candidate-audit-card";
        
        const title = document.createElement("div");
        title.className = "candidate-audit-title";
        title.innerHTML = `
            <span>Candidate: <b>${profile.full_name || 'Unnamed'}</b> (ID: ${profile.candidate_id})</span>
            <span style="color:var(--success)">Overall Confidence: ${profile.overall_confidence}</span>
        `;
        card.appendChild(title);
        
        const table = document.createElement("table");
        table.className = "audit-table";
        table.innerHTML = `
            <thead>
                <tr>
                    <th style="width:20%">Field</th>
                    <th style="width:50%">Winning Source File</th>
                    <th style="width:30%">Resolution Method</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
        
        const tbody = table.querySelector("tbody");
        
        if (profile.provenance && profile.provenance.length > 0) {
            profile.provenance.forEach(prov => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td><b>${prov.field}</b></td>
                    <td><span class="badge-source">${prov.source}</span></td>
                    <td><span class="badge-method">${prov.method}</span></td>
                </tr>
                `;
                tbody.appendChild(tr);
            });
        } else {
            tbody.innerHTML = '<tr><td colspan="3" class="empty-state">No provenance metadata found.</td></tr>';
        }
        
        card.appendChild(table);
        container.appendChild(card);
    });
}

function copyToClipboard(elementId) {
    const code = document.getElementById(elementId).textContent;
    navigator.clipboard.writeText(code).then(() => {
        const btn = document.querySelector(`[data-tab]`); // fallback
        alert("Copied to clipboard!");
    }).catch(err => {
        console.error("Clipboard copy failed: ", err);
    });
}
