"""Identity normalization shared by evidence approval and the actor registry.

Collapses cosmetic differences so an approver cannot disguise itself as an
independent actor behind invisible or normalization-equivalent characters.
"""

import unicodedata


def normalize_identity(value: str) -> str:
    """NFKC-fold, drop control/format characters (zero-width space, ZWNJ, BOM),
    strip surrounding whitespace and casefold, so two identities that render
    identically to a human auditor compare equal."""
    normalized = unicodedata.normalize("NFKC", value)
    visible = "".join(
        character for character in normalized if unicodedata.category(character) not in ("Cc", "Cf")
    )
    return visible.strip().casefold()
