from flask import Flask, render_template, request, jsonify
from core.ai_engine import AndKinAI

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif"
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    question = request.form.get("message", "").strip()
    image = request.files.get("image")

    research = question.lower().startswith("/research")
    if research:
        question = question[len("/research"):].strip()

    image_bytes = None
    image_mime_type = None

    if image and image.filename:
        image_mime_type = image.mimetype

        if image_mime_type not in ALLOWED_IMAGE_TYPES:
            return jsonify({
                "error": "Please upload a JPEG, PNG, WEBP or GIF image."
            }), 400

        image_bytes = image.read()

    if not question and not image_bytes:
        return jsonify({
            "error": "Enter a question or upload an image."
        }), 400

    try:
        ai = AndKinAI()

        result = ai.generate_response(
            question,
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
            research=research
        )

        sources = result.get("sources", [])
        grounded = result.get("grounded", False)

        if grounded:
            status = "Google Search sources returned — review citations"
        elif research:
            status = "Research requested, but no source citations were returned"
        else:
            status = "Not independently verified"

        return jsonify({
            "answer": result.get("answer", ""),
            "sources": sources,
            "provider": ai.last_provider,
            "model": ai.last_model,
            "latency_ms": ai.last_latency_ms,
            "evidence_status": status,
            "research": research
        })

    except Exception:
        app.logger.exception("ANDKIN AI error")
        return jsonify({
            "error": "ANDKIN AI could not complete your request. Please try again."
        }), 503


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "The upload is too large. Please choose an image under 8 MB."
    }), 413


if __name__ == "__main__":
    app.run(debug=True)
