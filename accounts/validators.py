import os
from django.core.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE_MB = 5


def validate_image_file(file):
    """Valide l'extension, la taille (<= 5 Mo) et l'intégrité Pillow d'une image."""
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f"Format non autorisé ({ext}). Formats acceptés : JPG, PNG, WEBP."
        )
    if file.size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f"L'image dépasse la taille maximale autorisée ({MAX_IMAGE_SIZE_MB} Mo)."
        )
    try:
        from PIL import Image
        img = Image.open(file)
        img.verify()
        file.seek(0)
    except Exception:
        raise ValidationError("Le fichier téléchargé n'est pas une image valide.")
