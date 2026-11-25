"""images.py – Image processing and validation utility for BuildBridge."""
import os
import uuid
from pathlib import Path
from PIL import Image
from config import Config

def process_and_save_image(file_storage, target_folder=None, max_dim=1280, quality=85):
    """Validate, resize and save an uploaded image file using Pillow.

    Parameters:
        file_storage: Werkzeug FileStorage object from request.files
        target_folder: Directory path to save to (defaults to Config.UPLOAD_FOLDER)
        max_dim: Max width or height in pixels (1280px per spec)
        quality: JPEG/WebP compression quality (85)

    Returns:
        str: Relative web path to saved image, e.g. '/static/uploads/abc123.webp',
             or None if file is invalid.
    """
    if not file_storage or not file_storage.filename:
        return None

    filename = file_storage.filename.lower()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in Config.ALLOWED_IMAGE_EXTENSIONS:
        return None

    dest_dir = Path(target_folder or Config.UPLOAD_FOLDER)
    dest_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Validate that the file is an actual image
        image = Image.open(file_storage.stream)
        image.verify()

        # Re-open after verify() per Pillow specification
        file_storage.stream.seek(0)
        image = Image.open(file_storage.stream)

        # Handle EXIF rotation if present
        try:
            from PIL import ImageOps
            image = ImageOps.exif_transpose(image)
        except Exception:
            pass

        # Resize while maintaining aspect ratio
        w, h = image.size
        if w > max_dim or h > max_dim:
            image.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        # Convert RGBA / P to RGB if saving as JPEG or WebP
        if image.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1] if "A" in image.mode else None)
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")

        # Save as optimized WebP
        unique_name = f"bb_{uuid.uuid4().hex[:16]}.webp"
        output_path = dest_dir / unique_name
        image.save(output_path, "WEBP", quality=quality, method=6)

        return f"/static/uploads/{unique_name}"
    except Exception as e:
        print(f"Image processing error: {e}")
        return None
