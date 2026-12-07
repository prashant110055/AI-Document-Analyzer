
const API_BASE = "http://127.0.0.1:5000/api";

let selectedFile = null;
let documents = [];

const pageTitles = {
    dashboard: "Dashboard",
    documents: "My Documents",
    upload: "Upload Document",
    chat: "AI Document Chat",
    summary: "Document Summary",
    keypoints: "Key Points"
};

document.addEventListener("DOMContentLoaded", () => {
    initializeNavigation();
    initializeUpload();
    initializeChat();
    initializeSummary();
    initializeKeypoints();
    loadDocuments();
});

// ----------------------------------
// API HELPER
// ----------------------------------

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_BASE}${endpoint}`, options);

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.error || "Something went wrong");
    }

    return data;
}

// ----------------------------------
// NAVIGATION
// ----------------------------------

function initializeNavigation() {
    document.querySelectorAll("[data-section]").forEach(link => {
        link.addEventListener("click", event => {
            event.preventDefault();

            const section = link.dataset.section;
            showSection(section);

            document.getElementById("sidebar")?.classList.remove("active");
        });
    });

    document.querySelectorAll("[data-navigate]").forEach(button => {
        button.addEventListener("click", () => {
            showSection(button.dataset.navigate);
        });
    });

    document.getElementById("menuToggle")?.addEventListener("click", () => {
        document.getElementById("sidebar")?.classList.toggle("active");
    });
}

function showSection(sectionName) {
    document.querySelectorAll(".page-section").forEach(section => {
        section.classList.remove("active");
    });

    const selectedSection = document.getElementById(sectionName);

    if (selectedSection) {
        selectedSection.classList.add("active");
    }

    document.querySelectorAll("[data-section]").forEach(link => {
        link.classList.toggle(
            "active",
            link.dataset.section === sectionName
        );
    });

    const title = document.getElementById("pageTitle");

    if (title) {
        title.textContent = pageTitles[sectionName] || "Dashboard";
    }
}

// ----------------------------------
// DOCUMENT MANAGEMENT
// ----------------------------------

async function loadDocuments() {
    try {
        const data = await apiRequest("/documents/");

        documents = Array.isArray(data)
            ? data
            : data.documents || data.data || [];

        renderDocuments();
        updateDashboardStats();
        populateDocumentSelectors();

    } catch (error) {
        console.error("Document loading error:", error);

        const container = document.getElementById("allDocuments");

        if (container) {
            container.textContent =
                "Unable to load documents. Check whether the Flask backend is running.";
        }
    }
}

function updateDashboardStats() {
    const totalDocuments = document.getElementById("totalDocuments");
    const totalPages = document.getElementById("totalPages");

    if (totalDocuments) {
        totalDocuments.textContent = documents.length;
    }

    if (totalPages) {
        totalPages.textContent = documents.reduce(
            (total, doc) => total + Number(doc.total_pages || 0),
            0
        );
    }
}

function renderDocuments() {
    const allDocuments = document.getElementById("allDocuments");
    const recentDocuments = document.getElementById("recentDocuments");

    if (!documents.length) {
        const empty = createEmptyState("No documents uploaded yet.");

        if (allDocuments) {
            allDocuments.replaceChildren(empty.cloneNode(true));
        }

        if (recentDocuments) {
            recentDocuments.replaceChildren(
                createEmptyState("Your recent documents will appear here.")
            );
        }

        return;
    }

    if (allDocuments) {
        allDocuments.replaceChildren(
            ...documents.map(createDocumentCard)
        );
    }

    if (recentDocuments) {
        recentDocuments.replaceChildren(
            ...documents.slice(0, 4).map(createDocumentCard)
        );
    }
}

function createDocumentCard(doc) {
    const card = document.createElement("div");
    card.className = "document-card";

    const title = document.createElement("h3");
    title.textContent = doc.filename || "Untitled PDF";

    const details = document.createElement("p");
    details.textContent =
        `${doc.total_pages || 0} pages · ` +
        `${doc.total_chunks || 0} text chunks`;

    const date = document.createElement("small");
    date.textContent = doc.upload_date
        ? `Uploaded: ${new Date(doc.upload_date).toLocaleDateString()}`
        : "Recently uploaded";

    const button = document.createElement("button");
    button.className = "btn btn-primary";
    button.textContent = "Ask Questions";

    button.addEventListener("click", () => {
        populateDocumentSelectors(doc.document_id);
        showSection("chat");
    });

    card.append(title, details, date, button);

    return card;
}

function createEmptyState(message) {
    const element = document.createElement("div");
    element.className = "empty-state";
    element.textContent = message;
    return element;
}

function populateDocumentSelectors(selectedId = "") {
    const selectors = [
        document.getElementById("chatDocument"),
        document.getElementById("summaryDocument"),
        document.getElementById("keypointsDocument")
    ].filter(Boolean);

    selectors.forEach(select => {
        const previousValue = selectedId || select.value;

        select.replaceChildren();

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "Select a document";

        select.appendChild(placeholder);

        documents.forEach(doc => {
            const option = document.createElement("option");
            option.value = doc.document_id;
            option.textContent = doc.filename || "Untitled PDF";
            select.appendChild(option);
        });

        if (previousValue) {
            select.value = previousValue;
        }
    });
}

// ----------------------------------
// PDF UPLOAD
// ----------------------------------

function initializeUpload() {
    const pdfInput = document.getElementById("pdfInput");
    const browseButton = document.getElementById("browseButton");
    const dropZone = document.getElementById("dropZone");
    const uploadButton = document.getElementById("uploadButton");

    browseButton?.addEventListener("click", () => {
        pdfInput?.click();
    });

    pdfInput?.addEventListener("change", () => {
        handleFileSelection(pdfInput.files[0]);
    });

    dropZone?.addEventListener("dragover", event => {
        event.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone?.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone?.addEventListener("drop", event => {
        event.preventDefault();
        dropZone.classList.remove("dragover");

        handleFileSelection(event.dataTransfer.files[0]);
    });

    uploadButton?.addEventListener("click", uploadDocument);
}

function handleFileSelection(file) {
    if (!file) return;

    const status = document.getElementById("uploadStatus");

    if (file.type !== "application/pdf" &&
        !file.name.toLowerCase().endsWith(".pdf")) {
        selectedFile = null;
        setStatus(status, "Please select a valid PDF file.", "error");
        return;
    }

    selectedFile = file;

    const selectedFileElement = document.getElementById("selectedFile");

    if (selectedFileElement) {
        selectedFileElement.textContent =
            `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    }

    setStatus(status, "PDF selected successfully.", "success");
}

async function uploadDocument() {
    const status = document.getElementById("uploadStatus");

    if (!selectedFile) {
        setStatus(status, "Please select a PDF file first.", "error");
        return;
    }

    const button = document.getElementById("uploadButton");
    button.disabled = true;
    button.textContent = "Uploading...";

    try {
        const formData = new FormData();
        formData.append("file", selectedFile);

        const result = await apiRequest("/documents/upload", {
            method: "POST",
            body: formData
        });

        setStatus(
            status,
            `Uploaded successfully! ${result.total_pages || 0} pages processed.`,
            "success"
        );

        selectedFile = null;

        const pdfInput = document.getElementById("pdfInput");
        const selectedFileElement = document.getElementById("selectedFile");

        if (pdfInput) pdfInput.value = "";
        if (selectedFileElement) selectedFileElement.textContent = "";

        await loadDocuments();

    } catch (error) {
        setStatus(status, error.message, "error");
    } finally {
        button.disabled = false;
        button.textContent = "Upload Document";
    }
}

// ----------------------------------
// AI DOCUMENT CHAT
// ----------------------------------

function initializeChat() {
    document.getElementById("askButton")
        ?.addEventListener("click", askQuestion);

    document.getElementById("questionInput")
        ?.addEventListener("keydown", event => {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                askQuestion();
            }
        });
}

async function askQuestion() {
    const documentId = document.getElementById("chatDocument")?.value;
    const questionInput = document.getElementById("questionInput");
    const question = questionInput?.value.trim();
    const status = document.getElementById("chatStatus");
    const chatWindow = document.getElementById("chatWindow");

    if (!documentId) {
        setStatus(status, "Please select a document.", "error");
        return;
    }

    if (!question) {
        setStatus(status, "Please enter a question.", "error");
        return;
    }

    addChatMessage("You", question, "user-message");

    questionInput.value = "";

    setStatus(status, "Generating answer...", "loading");

    const button = document.getElementById("askButton");
    button.disabled = true;

    try {
        const result = await apiRequest("/chat/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                document_id: documentId,
                question: question
            })
        });

        addChatMessage(
            "AI Assistant",
            result.answer || "No answer received.",
            "ai-message"
        );

        if (Array.isArray(result.sources)) {
            addSources(result.sources);
        }

        setStatus(status, "Answer generated successfully.", "success");

    } catch (error) {
        setStatus(status, error.message, "error");
        addChatMessage("Error", error.message, "error-message");
    } finally {
        button.disabled = false;
    }
}


function addChatMessage(sender, message, className) {
    const chatWindow = document.getElementById("chatWindow");
    if (!chatWindow) return;

    const wrapper = document.createElement("div");
    wrapper.className = `chat-message ${className}`;

    const heading = document.createElement("strong");
    heading.textContent = sender;

    const content = document.createElement("div");
    content.className = "chat-message-content";

    // Safely render Markdown instead of displaying raw symbols
    renderChatMarkdown(content, message);

    wrapper.append(heading, content);
    chatWindow.appendChild(wrapper);

    chatWindow.scrollTop = chatWindow.scrollHeight;
}


function renderChatMarkdown(container, markdown) {
    const lines = String(markdown || "").replace(/\r/g, "").split("\n");

    let paragraphLines = [];
    let currentList = null;

    function addInlineFormatting(parent, text) {
        const regex = /(\*\*[\s\S]+?\*\*|\*[^*\n]+\*)/g;
        let lastIndex = 0;
        let match;

        while ((match = regex.exec(text)) !== null) {
            parent.appendChild(
                document.createTextNode(text.slice(lastIndex, match.index))
            );

            const token = match[0];

            if (token.startsWith("**")) {
                const strong = document.createElement("strong");
                strong.textContent = token.slice(2, -2);
                parent.appendChild(strong);
            } else {
                const italic = document.createElement("em");
                italic.textContent = token.slice(1, -1);
                parent.appendChild(italic);
            }

            lastIndex = regex.lastIndex;
        }

        parent.appendChild(
            document.createTextNode(text.slice(lastIndex))
        );
    }

    function flushParagraph() {
        if (!paragraphLines.length) return;

        const paragraph = document.createElement("p");
        addInlineFormatting(
            paragraph,
            paragraphLines.join(" ").trim()
        );

        container.appendChild(paragraph);
        paragraphLines = [];
    }

    function closeList() {
        currentList = null;
    }

    lines.forEach(line => {
        const trimmed = line.trim();

        // Blank lines separate paragraphs
        if (!trimmed) {
            flushParagraph();
            closeList();
            return;
        }

        // Markdown headings
        const headingMatch = trimmed.match(/^#{1,3}\s+(.*)$/);

        if (headingMatch) {
            flushParagraph();
            closeList();

            const heading = document.createElement("h4");
            addInlineFormatting(heading, headingMatch[1]);
            container.appendChild(heading);
            return;
        }

        // Bullet points
        const bulletMatch = trimmed.match(/^[-*]\s+(.*)$/);

        if (bulletMatch) {
            flushParagraph();

            if (!currentList) {
                currentList = document.createElement("ul");
                currentList.className = "chat-markdown-list";
                container.appendChild(currentList);
            }

            const item = document.createElement("li");
            addInlineFormatting(item, bulletMatch[1]);
            currentList.appendChild(item);
            return;
        }

        // Ordinary lines belong to the same paragraph
        closeList();
        paragraphLines.push(trimmed);
    });

    flushParagraph();
}




function addSources(sources) {
    const chatWindow = document.getElementById("chatWindow");

    if (!chatWindow || !sources.length) return;

    const wrapper = document.createElement("div");
    wrapper.className = "chat-message source-message";

    const heading = document.createElement("strong");
    heading.className = "sources-heading";
    heading.textContent = "Referenced Sources";

    const description = document.createElement("p");
    description.className = "sources-description";
    description.textContent =
        `${sources.length} relevant document sections retrieved`;

    wrapper.append(heading, description);

    sources.forEach((source, index) => {
        const card = document.createElement("div");
        card.className = "source-card";

        const top = document.createElement("div");
        top.className = "source-card-top";

        const sourceTitle = document.createElement("strong");
        sourceTitle.textContent = `Source ${index + 1}`;

        const score = document.createElement("span");
        score.className = "source-score";

        const similarity = Number(source.similarity_score || 0);

        score.textContent =
            `${(similarity * 100).toFixed(1)}% match`;

        top.append(sourceTitle, score);

        const metadata = document.createElement("div");
        metadata.className = "source-metadata";
        metadata.textContent =
            `Page ${source.page_number} · Chunk ${source.chunk_index}`;

        const preview = document.createElement("p");
        preview.className = "source-preview";
        preview.textContent = source.text || "No preview available.";

        card.append(top, metadata, preview);
        wrapper.appendChild(card);
    });

    chatWindow.appendChild(wrapper);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}


// ----------------------------------
// DOCUMENT SUMMARIZATION
// ----------------------------------

function initializeSummary() {
    document.getElementById("summaryButton")
        ?.addEventListener("click", generateSummary);
}

async function generateSummary() {
    const documentId = document.getElementById("summaryDocument")?.value;
    const status = document.getElementById("summaryStatus");
    const resultContainer = document.getElementById("summaryResult");
    const button = document.getElementById("summaryButton");

    if (!documentId) {
        setStatus(status, "Please select a document.", "error");
        return;
    }

    button.disabled = true;
    button.textContent = "Generating Summary...";

    try {
        setStatus(status, "Analyzing document sections...", "loading");

        const result = await apiRequest(
            `/summarize/${encodeURIComponent(documentId)}`,
            { method: "POST" }
        );

        if (resultContainer) {
            resultContainer.replaceChildren(
                createFormattedText(result.summary || "No summary returned.")
            );
        }

        setStatus(status, "Summary generated successfully.", "success");

    } catch (error) {
        setStatus(status, error.message, "error");
    } finally {
        button.disabled = false;
        button.textContent = "Generate Summary";
    }
}

// ----------------------------------
// KEY POINT EXTRACTION
// ----------------------------------

function initializeKeypoints() {
    document.getElementById("keypointsButton")
        ?.addEventListener("click", generateKeypoints);
}

async function generateKeypoints() {
    const documentId = document.getElementById("keypointsDocument")?.value;
    const status = document.getElementById("keypointsStatus");
    const resultContainer = document.getElementById("keypointsResult");
    const button = document.getElementById("keypointsButton");

    if (!documentId) {
        setStatus(status, "Please select a document.", "error");
        return;
    }

    button.disabled = true;
    button.textContent = "Extracting...";

    try {
        setStatus(status, "Extracting important information...", "loading");

        const result = await apiRequest(
            `/keypoints/${encodeURIComponent(documentId)}`,
            { method: "POST" }
        );

        if (resultContainer) {
            resultContainer.replaceChildren();

            addResultList(
                resultContainer,
                "Important Key Points",
                result.key_points
            );

            addKeywordTags(
                resultContainer,
                "Keywords",
                result.keywords
            );

            addResultList(
                resultContainer,
                "Major Findings",
                result.major_findings
            );
        }

        setStatus(status, "Key points extracted successfully.", "success");

    } catch (error) {
        setStatus(status, error.message, "error");
    } finally {
        button.disabled = false;
        button.textContent = "Extract Key Points";
    }
}

function addResultList(container, headingText, items) {
    const section = document.createElement("div");
    section.className = "result-section";

    const heading = document.createElement("h3");
    heading.textContent = headingText;

    const list = document.createElement("ul");

    (items || []).forEach(item => {
        const li = document.createElement("li");
        li.textContent = item;
        list.appendChild(li);
    });

    section.append(heading, list);
    container.appendChild(section);
}

function addKeywordTags(container, headingText, keywords) {
    const section = document.createElement("div");
    section.className = "result-section";

    const heading = document.createElement("h3");
    heading.textContent = headingText;

    const tags = document.createElement("div");
    tags.className = "keyword-tags";

    (keywords || []).forEach(keyword => {
        const tag = document.createElement("span");
        tag.className = "keyword-tag";
        tag.textContent = keyword;
        tags.appendChild(tag);
    });

    section.append(heading, tags);
    container.appendChild(section);
}

// ----------------------------------
// FORMATTED TEXT DISPLAY
// ----------------------------------


function createFormattedText(text) {
    const container = document.createElement("div");
    container.className = "summary-document";

    const lines = String(text || "").split("\n");
    let currentList = null;

    function appendInline(parent, content) {
        const parts = content.split(/(\*\*.*?\*\*)/g);

        parts.forEach(part => {
            if (part.startsWith("**") && part.endsWith("**")) {
                const strong = document.createElement("strong");
                strong.textContent = part.slice(2, -2);
                parent.appendChild(strong);
            } else if (part) {
                parent.appendChild(document.createTextNode(part));
            }
        });
    }

    function closeList() {
        currentList = null;
    }

    lines.forEach(line => {
        const trimmed = line.trim();

        if (!trimmed) {
            closeList();
            return;
        }

        // Numbered section headings
        const numberedHeading = trimmed.match(
            /^\*\*(\d+\.\s+.*?)\*\*$/
        );

        // Markdown headings
        const markdownHeading = trimmed.match(/^#{1,3}\s+(.*)$/);

        if (numberedHeading || markdownHeading) {
            closeList();

            const heading = document.createElement("h3");
            heading.className = "summary-heading";

            heading.textContent = numberedHeading
                ? numberedHeading[1]
                : markdownHeading[1].replace(/\*\*/g, "");

            container.appendChild(heading);
            return;
        }

        // Bullet points
        const bullet = trimmed.match(/^[-*]\s+(.*)$/);

        if (bullet) {
            if (!currentList) {
                currentList = document.createElement("ul");
                currentList.className = "summary-list";
                container.appendChild(currentList);
            }

            const item = document.createElement("li");
            appendInline(item, bullet[1]);
            currentList.appendChild(item);
            return;
        }

        closeList();

        // Regular paragraph
        const paragraph = document.createElement("p");
        paragraph.className = "summary-paragraph";

        appendInline(paragraph, trimmed);

        container.appendChild(paragraph);
    });

    return container;
}


// ----------------------------------
// STATUS MESSAGES
// ----------------------------------

function setStatus(element, message, type = "") {
    if (!element) return;

    element.textContent = message;
    element.className = `status-message ${type}`;
}
