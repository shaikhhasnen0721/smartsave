import os
import uuid
from PIL import Image, UnidentifiedImageError
from flask import current_app
from werkzeug.utils import secure_filename


def allowed_receipt_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_RECEIPT_EXTENSIONS"]


def save_receipt_image(file_storage, user_id: int) -> tuple[str | None, str | None]:
    """
    Validate and save an uploaded receipt image under instance/uploads/<user_id>/.
    Returns (relative_filename, error_message).
    """
    if not file_storage or not file_storage.filename:
        return None, None

    original = secure_filename(file_storage.filename)
    if not allowed_receipt_file(original):
        return None, "Invalid receipt file type. Allowed formats: PNG, JPG, JPEG, WEBP."

    # Verify actual image integrity with Pillow
    try:
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            img.verify()
        file_storage.stream.seek(0)
    except (UnidentifiedImageError, OSError, Exception):
        return None, "Uploaded file is not a valid image."

    ext = original.rsplit(".", 1)[1].lower()
    unique_name = f"receipt_{uuid.uuid4().hex}.{ext}"
    user_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(user_id))
    os.makedirs(user_dir, exist_ok=True)
    save_path = os.path.join(user_dir, unique_name)
    file_storage.save(save_path)
    return unique_name, None


def delete_receipt_image(user_id: int, filename: str | None) -> None:
    """Safely remove a user's receipt image from disk if it exists."""
    if not filename:
        return
    safe_name = os.path.basename(filename)
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], str(user_id), safe_name)
    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass
