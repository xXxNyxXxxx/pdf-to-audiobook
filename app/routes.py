import time
import uuid
from pathlib import Path
from flask import (
    Blueprint,
    current_app,
    jsonify,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

from app.services.pdf_extractor import PDFExtractionError, extract_text_from_pdf
from app.services.tts import TTSProviderError, get_tts_provider

main_bp = Blueprint("main", __name__)


def _is_allowed_pdf(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]


def _cleanup_old_audio(max_age_seconds: int = 3600) -> None:
    """Remove generated MP3 files older than max_age_seconds to keep disk usage clean."""
    audio_dir = Path(current_app.config["AUDIO_FOLDER"])
    now = time.time()
    for mp3_file in audio_dir.glob("*.mp3"):
        try:
            if now - mp3_file.stat().st_mtime > max_age_seconds:
                mp3_file.unlink()
        except OSError:
            pass


@main_bp.app_errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": "Uploaded PDF exceeds the 10 MB size limit."}), 413


@main_bp.get("/")
def index():
    try:
        tts = get_tts_provider()
        voices = tts.get_available_voices()
        remaining_quota = tts.get_remaining_quota()
        provider_name = tts.provider_name
        init_error = None
    except TTSProviderError as exc:
        voices = []
        remaining_quota = None
        provider_name = "TTS Engine"
        init_error = str(exc)

    return render_template(
        "index.html",
        voices=voices,
        remaining_quota=remaining_quota,
        provider_name=provider_name,
        init_error=init_error,
    )


@main_bp.post("/inspect")
def inspect_pdf():
    if "pdf_file" not in request.files:
        return jsonify({"error": "No PDF file uploaded."}), 400

    file = request.files["pdf_file"]
    if not file.filename or not _is_allowed_pdf(file.filename):
        return jsonify({"error": "Please upload a valid .pdf file."}), 400

    try:
        start_page = int(request.form.get("start_page", 1))
        end_page_raw = request.form.get("end_page", "").strip()
        end_page = int(end_page_raw) if end_page_raw else None
    except ValueError:
        return jsonify({"error": "Page numbers must be valid integers."}), 400

    safe_name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    temp_pdf_path = Path(current_app.config["UPLOAD_FOLDER"]) / safe_name

    try:
        file.save(temp_pdf_path)
        doc = extract_text_from_pdf(
            pdf_path=temp_pdf_path,
            start_page=start_page,
            end_page=end_page,
        )
        return jsonify(
            {
                "filename": file.filename,
                "total_pages": doc.total_pages,
                "start_page": doc.start_page,
                "end_page": doc.end_page,
                "character_count": doc.character_count,
                "text": doc.text,
            }
        )
    except PDFExtractionError as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        if temp_pdf_path.exists():
            temp_pdf_path.unlink()


@main_bp.post("/synthesize")
def synthesize_audio():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    voice_id = (data.get("voice_id") or "").strip()

    if not text:
        return jsonify({"error": "Extracted text is empty. Inspect a PDF first."}), 400
    if not voice_id:
        return jsonify({"error": "Please select a narrator voice."}), 400

    _cleanup_old_audio()

    output_filename = f"audiobook_{uuid.uuid4().hex[:10]}.mp3"
    output_path = Path(current_app.config["AUDIO_FOLDER"]) / output_filename

    try:
        tts = get_tts_provider()
        tts.synthesize(text=text, voice_id=voice_id, output_path=output_path)
        remaining_quota = tts.get_remaining_quota()

        return jsonify(
            {
                "audio_url": url_for("main.serve_audio", filename=output_filename),
                "download_url": url_for("main.serve_audio", filename=output_filename, download=1),
                "filename": output_filename,
                "remaining_quota": remaining_quota,
            }
        )
    except TTSProviderError as exc:
        return jsonify({"error": str(exc)}), 400


@main_bp.get("/audio/<path:filename>")
def serve_audio(filename: str):
    as_download = request.args.get("download") == "1"
    return send_from_directory(
        current_app.config["AUDIO_FOLDER"],
        filename,
        as_attachment=as_download,
    )