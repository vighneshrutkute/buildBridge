"""icons.py – Clean neutral-grey outline SVG placeholders (last-resort fallback when no listing photo exists)."""

CATEGORY_ILLUSTRATIONS = {
    "brick": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <rect x="20" y="34" width="38" height="20" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="62" y="34" width="38" height="20" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="34" y="58" width="52" height="20" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="20" y="82" width="38" height="18" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="62" y="82" width="38" height="18" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
    </svg>""",
    "cement": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <path d="M36 28 H84 L90 94 H30 L36 28 Z" stroke="#8C96A6" stroke-width="2.5" stroke-linejoin="round"/>
        <path d="M44 28 L40 20 H80 L76 28" stroke="#8C96A6" stroke-width="2.2" stroke-linejoin="round"/>
        <circle cx="60" cy="60" r="14" stroke="#8C96A6" stroke-width="2"/>
        <line x1="42" y1="84" x2="78" y2="84" stroke="#8C96A6" stroke-width="2" stroke-dasharray="4 4"/>
    </svg>""",
    "steel": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <line x1="24" y1="92" x2="88" y2="28" stroke="#8C96A6" stroke-width="4" stroke-linecap="round"/>
        <line x1="36" y1="100" x2="100" y2="36" stroke="#8C96A6" stroke-width="4" stroke-linecap="round"/>
        <line x1="42" y1="62" x2="54" y2="74" stroke="#8C96A6" stroke-width="2.5"/>
        <line x1="60" y1="44" x2="72" y2="56" stroke="#8C96A6" stroke-width="2.5"/>
    </svg>""",
    "tile": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <rect x="24" y="24" width="32" height="32" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="64" y="24" width="32" height="32" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="24" y="64" width="32" height="32" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="64" y="64" width="32" height="32" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
    </svg>""",
    "sand": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <path d="M20 92 Q60 32 100 92 Z" stroke="#8C96A6" stroke-width="2.5" stroke-linejoin="round"/>
        <circle cx="52" cy="72" r="2" fill="#8C96A6"/>
        <circle cx="66" cy="68" r="2" fill="#8C96A6"/>
        <circle cx="60" cy="82" r="2" fill="#8C96A6"/>
        <circle cx="44" cy="83" r="2" fill="#8C96A6"/>
    </svg>""",
    "timber": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <rect x="22" y="34" width="76" height="14" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="22" y="54" width="76" height="14" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="22" y="74" width="76" height="14" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
    </svg>""",
    "pipe": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <rect x="24" y="46" width="72" height="28" rx="3" stroke="#8C96A6" stroke-width="2.5"/>
        <ellipse cx="24" cy="60" rx="6" ry="14" stroke="#8C96A6" stroke-width="2.5"/>
        <ellipse cx="96" cy="60" rx="6" ry="14" stroke="#8C96A6" stroke-width="2.5"/>
    </svg>""",
    "door": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <rect x="34" y="22" width="52" height="76" rx="2" stroke="#8C96A6" stroke-width="2.5"/>
        <rect x="42" y="30" width="36" height="28" stroke="#8C96A6" stroke-width="2"/>
        <circle cx="76" cy="66" r="3" fill="#8C96A6"/>
    </svg>""",
    "electrical": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <rect x="32" y="26" width="56" height="68" rx="4" stroke="#8C96A6" stroke-width="2.5"/>
        <path d="M62 42 L52 62 H64 L58 80" stroke="#8C96A6" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>""",
    "paint": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill cat-ill-neutral">
        <path d="M36 40 H84 L80 94 H40 L36 40 Z" stroke="#8C96A6" stroke-width="2.5" stroke-linejoin="round"/>
        <path d="M34 40 Q60 20 86 40" stroke="#8C96A6" stroke-width="2.5" fill="none"/>
        <line x1="42" y1="64" x2="78" y2="64" stroke="#8C96A6" stroke-width="2"/>
    </svg>""",
}

def get_category_svg(category_slug_or_icon):
    """Return clean neutral-grey outline SVG placeholder for category."""
    key = str(category_slug_or_icon).lower()
    for cat_key in CATEGORY_ILLUSTRATIONS:
        if cat_key in key:
            return CATEGORY_ILLUSTRATIONS[cat_key]
    return CATEGORY_ILLUSTRATIONS["brick"]
