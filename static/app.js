const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const fileInfo = document.getElementById("file-info");
const fileName = document.getElementById("file-name");
const fileSize = document.getElementById("file-size");
const clearFileBtn = document.getElementById("clear-file");
const uploadBtn = document.getElementById("upload-btn");
const uploadSection = document.getElementById("upload-section");
const progressSection = document.getElementById("progress-section");
const progressMessage = document.getElementById("progress-message");
const errorSection = document.getElementById("error-section");
const errorMessage = document.getElementById("error-message");
const retryBtn = document.getElementById("retry-btn");
const resultSection = document.getElementById("result-section");
const blogTitle = document.getElementById("blog-title");
const blogMeta = document.getElementById("blog-meta");
const blogTags = document.getElementById("blog-tags");
const blogContent = document.getElementById("blog-content");
const blogMarkdown = document.getElementById("blog-markdown");
const downloadBtn = document.getElementById("download-btn");
const copyBtn = document.getElementById("copy-btn");
const newBtn = document.getElementById("new-btn");

let selectedFile = null;
let currentJobId = null;
let pollInterval = null;
let rawMarkdown = "";

// --- File Selection ---

dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("drag-over");
    if (e.dataTransfer.files.length > 0) {
        selectFile(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
        selectFile(fileInput.files[0]);
    }
});

clearFileBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    clearFile();
});

function selectFile(file) {
    const allowed = [".mp4", ".webm", ".mkv", ".avi", ".mov"];
    const ext = "." + file.name.split(".").pop().toLowerCase();
    if (!allowed.includes(ext)) {
        showToast("Unsupported file type. Please upload a video file.");
        return;
    }
    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatSize(file.size);
    fileInfo.classList.remove("hidden");
    uploadBtn.disabled = false;
}

function clearFile() {
    selectedFile = null;
    fileInput.value = "";
    fileInfo.classList.add("hidden");
    uploadBtn.disabled = true;
}

function formatSize(bytes) {
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

// --- Upload ---

uploadBtn.addEventListener("click", async () => {
    if (!selectedFile) return;

    uploadBtn.disabled = true;
    uploadBtn.textContent = "Uploading...";

    try {
        const formData = new FormData();
        formData.append("file", selectedFile);

        const response = await fetch("/api/upload", {
            method: "POST",
            body: formData,
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Upload failed.");
        }

        const data = await response.json();
        currentJobId = data.job_id;

        showSection("progress");
        startPolling(currentJobId);
    } catch (err) {
        showError(err.message);
    }
});

// --- Polling ---

const STATUS_MESSAGES = {
    pending: "Preparing your video...",
    extracting_audio: "Extracting audio from video...",
    transcribing: "Transcribing audio to text (this may take a few minutes)...",
    generating: "Generating your SEO-optimized blog post...",
    completed: "Done!",
    failed: "Processing failed.",
};

const STEP_ORDER = ["extracting_audio", "transcribing", "generating"];

function startPolling(jobId) {
    pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/jobs/${jobId}`);
            const data = await response.json();

            updateProgress(data.status);

            if (data.status === "completed") {
                clearInterval(pollInterval);
                renderResult(data.blog_post);
                showSection("result");
            } else if (data.status === "failed") {
                clearInterval(pollInterval);
                showError(data.error || "An unknown error occurred.");
            }
        } catch {
            // Network error — keep polling
        }
    }, 2000);
}

function updateProgress(status) {
    progressMessage.textContent = STATUS_MESSAGES[status] || "Processing...";

    const currentIdx = STEP_ORDER.indexOf(status);
    document.querySelectorAll(".step").forEach((stepEl) => {
        const stepName = stepEl.dataset.step;
        const stepIdx = STEP_ORDER.indexOf(stepName);

        stepEl.classList.remove("active", "completed");
        if (stepIdx < currentIdx) {
            stepEl.classList.add("completed");
        } else if (stepIdx === currentIdx) {
            stepEl.classList.add("active");
        }
    });
}

// --- Result Rendering ---

function renderResult(blogPost) {
    blogTitle.textContent = blogPost.title;
    blogMeta.textContent = blogPost.meta_description;

    blogTags.innerHTML = "";
    blogPost.tags.forEach((tag) => {
        const span = document.createElement("span");
        span.className = "tag";
        span.textContent = tag;
        blogTags.appendChild(span);
    });

    // Render markdown preview
    blogContent.innerHTML = marked.parse(blogPost.content);

    // Store raw markdown for copy/download
    rawMarkdown = blogPost.content;
    blogMarkdown.textContent = blogPost.content;
}

// --- Tabs ---

document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");

        const target = tab.dataset.tab;
        document.getElementById("tab-preview").classList.toggle("hidden", target !== "preview");
        document.getElementById("tab-markdown").classList.toggle("hidden", target !== "markdown");
    });
});

// --- Actions ---

downloadBtn.addEventListener("click", async () => {
    if (!currentJobId) return;
    window.location.href = `/api/jobs/${currentJobId}/download`;
});

copyBtn.addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(rawMarkdown);
        showToast("Copied to clipboard!");
    } catch {
        showToast("Failed to copy.");
    }
});

newBtn.addEventListener("click", () => {
    clearFile();
    uploadBtn.textContent = "Convert to Blog Post";
    currentJobId = null;
    rawMarkdown = "";
    showSection("upload");
});

retryBtn.addEventListener("click", () => {
    uploadBtn.textContent = "Convert to Blog Post";
    uploadBtn.disabled = !selectedFile;
    showSection("upload");
});

// --- Helpers ---

function showSection(name) {
    uploadSection.classList.toggle("hidden", name !== "upload");
    progressSection.classList.toggle("hidden", name !== "progress");
    errorSection.classList.toggle("hidden", name !== "error");
    resultSection.classList.toggle("hidden", name !== "result");
}

function showError(message) {
    errorMessage.textContent = message;
    showSection("error");
}

function showToast(message) {
    const existing = document.querySelector(".toast");
    if (existing) existing.remove();

    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2500);
}
