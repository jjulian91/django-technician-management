"""
Validators for technician management
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

try:
    import emoji
    EMOJI_AVAILABLE = True
except ImportError:
    EMOJI_AVAILABLE = False


def no_emojis(value):
    """Validate that value contains no emojis"""
    if not EMOJI_AVAILABLE:
        return  # Skip validation if emoji library not available
    
    allchars = [str for str in value]
    if any([c for c in allchars if c in emoji.EMOJI_DATA]):
        raise ValidationError(
            _("Emojis are not allowed"),
        )

