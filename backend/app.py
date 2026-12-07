
from flask import Flask, jsonify
from flask_cors import CORS
from routes.document_routes import document_bp
from database.mongodb import client
import os
from routes.chat_routes import chat_bp
from routes.summary_routes import summary_bp
from routes.keypoints_routes import keypoints_bp

app = Flask(__name__)

# Application configuration
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

CORS(app)

# Register API routes
app.register_blueprint(document_bp, url_prefix="/api/documents")
app.register_blueprint(
    chat_bp,
    url_prefix="/api/chat"
)
app.register_blueprint(
    summary_bp,
    url_prefix="/api/summarize"
)
app.register_blueprint(
    keypoints_bp,
    url_prefix="/api/keypoints"
)

@app.route("/")
def home():
    return jsonify({
        "message": "AI Document Analyzer API",
        "status": "Running"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "healthy"
    })


if __name__ == "__main__":
    app.run(
        debug=True,
        port=5000
    )
