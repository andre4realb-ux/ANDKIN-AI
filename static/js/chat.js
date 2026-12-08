const form = document.getElementById("chat-form");
const input = document.getElementById("question");
const messages = document.getElementById("messages");
const button = form.querySelector('button[type="submit"]');
const imageInput = document.getElementById("image-input");
const preview = document.getElementById("image-preview");
const previewImage = document.getElementById("preview-image");
const removeImageButton = document.getElementById("remove-image");

let selectedImage = null;
let previewUrl = null;

function addMessage(text, type) {
    const element = document.createElement("div");
    element.className = type;
    element.textContent = text;
    messages.appendChild(element);
    element.scrollIntoView({ behavior: "smooth", block: "nearest" });
    return element;
}

function addSources(sources) {
    if (!Array.isArray(sources) || sources.length === 0) return;

    const container = document.createElement("div");
    container.className = "response-sources";

    const heading = document.createElement("strong");
    heading.textContent = "Research sources";
    container.appendChild(heading);

    const list = document.createElement("ul");

    sources.forEach((source) => {
        if (!source || typeof source.url !== "string") return;

        let parsedUrl;
        try {
            parsedUrl = new URL(source.url);
        } catch {
            return;
        }

        if (!["https:", "http:"].includes(parsedUrl.protocol)) return;

        const item = document.createElement("li");
        const link = document.createElement("a");

        link.href = parsedUrl.href;
        link.textContent = source.title || source.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        item.appendChild(link);
        list.appendChild(item);
    });

    if (list.children.length === 0) return;

    container.appendChild(list);
    messages.appendChild(container);
    container.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function clearImage() {
    selectedImage = null;
    imageInput.value = "";
    preview.hidden = true;
    previewImage.removeAttribute("src");

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        previewUrl = null;
    }
}

imageInput.addEventListener("change", () => {
    const file = imageInput.files[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
        addMessage("Please select a valid image.", "assistant");
        imageInput.value = "";
        return;
    }

    if (file.size > 7 * 1024 * 1024) {
        addMessage("Please choose an image smaller than 7 MB.", "assistant");
        imageInput.value = "";
        return;
    }

    selectedImage = file;

    if (previewUrl) URL.revokeObjectURL(previewUrl);

    previewUrl = URL.createObjectURL(file);
    previewImage.src = previewUrl;
    preview.hidden = false;
});

removeImageButton.addEventListener("click", clearImage);

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const question = input.value.trim();

    if (!question && !selectedImage) {
        input.focus();
        return;
    }

    addMessage(
        question || "Please analyse this image.",
        "user"
    );

    if (selectedImage) {
        addMessage("Image attached: " + selectedImage.name, "user");
    }

    const formData = new FormData();
    formData.append("message", question);

    if (selectedImage) {
        formData.append("image", selectedImage);
    }

    input.value = "";
    button.disabled = true;
    button.textContent = "Thinking...";

    try {
        const response = await fetch("/chat", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Request failed.");
        }

        addMessage(result.answer, "assistant");

        const details = [
            result.provider,
            result.model,
            result.latency_ms ? result.latency_ms + " ms" : null
        ].filter(Boolean).join(" · ");

        if (details) {
            addMessage("AI service: " + details, "response-meta");
        }

        addMessage(
            "Evidence status: " + result.evidence_status,
            "response-meta"
        );

        addSources(result.sources);

    } catch (error) {
        addMessage(error.message || "Something went wrong.", "assistant");
    } finally {
        clearImage();
        button.disabled = false;
        button.textContent = "Ask AI";
        input.focus();
    }
});
