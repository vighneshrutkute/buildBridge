"""images.py – Image processing and validation utility for BuildBridge.

Enforces:
  - Allowed file types: JPEG, PNG, WebP (validates magic bytes with Pillow, not just extension)
  - Max size: 5 MB before compression
  - EXIF orientation auto-transpose and full EXIF/GPS stripping for privacy
  - High-quality WebP resize (max 1280px on long edge, ~80 quality)
  - Helper to delete physical image files from disk when listing/account is removed.
"""
import os
import uuid
from pathlib import Path
from PIL import Image, ImageOps
from config import Config

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_FORMATS = {'JPEG', 'PNG', 'WEBP'}

def validate_and_process_image(file_storage, target_folder=None, max_dim=1280, quality=80):
    """Validate, clean, auto-rotate, resize and save uploaded image.

    Returns:
        tuple (web_path, error_message):
            web_path (str) if successful, e.g. '/static/uploads/bb_abc123.webp'
            error_message (str) if validation failed.
    """
    if not file_storage or not file_storage.filename:
        return None, "No file provided"

    filename = file_storage.filename.lower()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in Config.ALLOWED_IMAGE_EXTENSIONS:
        return None, f"Unsupported file type .{ext}. Allowed: JPG, PNG, WebP"

    # Check file size
    file_storage.stream.seek(0, os.SEEK_END)
    size_bytes = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size_bytes > MAX_UPLOAD_BYTES:
        return None, f"File exceeds 5 MB limit ({size_bytes / (1024*1024):.1f} MB)"

    dest_dir = Path(target_folder or Config.UPLOAD_FOLDER)
    dest_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Validate real file content format using Pillow
        image = Image.open(file_storage.stream)
        if image.format not in ALLOWED_FORMATS:
            return None, f"Invalid image format: {image.format}. Must be JPEG, PNG, or WebP."

        # Handle EXIF rotation before stripping EXIF
        try:
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass

        # Resize while maintaining aspect ratio
        w, h = image.size
        if w > max_dim or h > max_dim:
            image.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        # Convert RGBA/P to RGB for clean WebP compression
        if image.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1] if "A" in image.mode else None)
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")

        # Strip all EXIF / GPS metadata by saving raw pixels without exif kwarg
        unique_name = f"bb_{uuid.uuid4().hex[:16]}.webp"
        output_path = dest_dir / unique_name
        image.save(output_path, "WEBP", quality=quality, method=6)

        return f"/static/uploads/{unique_name}", None
    except Exception as e:
        return None, f"Failed to process image: {str(e)}"

def process_and_save_image(file_storage, target_folder=None, max_dim=1280, quality=80):
    """Backwards-compatible wrapper returning only the path or None."""
    path, _ = validate_and_process_image(file_storage, target_folder, max_dim, quality)
    return path

def delete_image_file(web_path):
    """Safely delete an uploaded image file from static/uploads."""
    if not web_path or not isinstance(web_path, str):
        return
    # Only allow deleting from /static/uploads/
    if not web_path.startswith('/static/uploads/'):
        return
    filename = os.path.basename(web_path)
    if not filename.startswith("bb_"):
        return
    file_path = Path(Config.UPLOAD_FOLDER) / filename
    try:
        if file_path.exists():
            file_path.unlink()
    except Exception as e:
        print(f"Warning: could not delete {file_path}: {e}")
