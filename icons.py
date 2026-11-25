"""icons.py – Inline SVG illustrations and icons for Blueprint & Brick design system."""

CATEGORY_ILLUSTRATIONS = {
    "brick": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <rect x="15" y="25" width="90" height="70" rx="4" fill="#F4EAE0" stroke="#E4572E" stroke-width="2.5" stroke-dasharray="4 2"/>
        <rect x="25" y="35" width="32" height="18" rx="2" fill="#E4572E" fill-opacity="0.2" stroke="#E4572E" stroke-width="2"/>
        <rect x="63" y="35" width="32" height="18" rx="2" fill="#E4572E" fill-opacity="0.2" stroke="#E4572E" stroke-width="2"/>
        <rect x="18" y="59" width="22" height="18" rx="2" fill="#E4572E" fill-opacity="0.3" stroke="#E4572E" stroke-width="2"/>
        <rect x="46" y="59" width="32" height="18" rx="2" fill="#E4572E" fill-opacity="0.3" stroke="#E4572E" stroke-width="2"/>
        <rect x="84" y="59" width="18" height="18" rx="2" fill="#E4572E" fill-opacity="0.3" stroke="#E4572E" stroke-width="2"/>
        <line x1="15" y1="95" x2="105" y2="95" stroke="#14213D" stroke-width="2"/>
    </svg>""",
    "cement": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <path d="M35 25 L85 25 L92 95 L28 95 Z" fill="#EAEFF5" stroke="#3A6EA5" stroke-width="2.5"/>
        <path d="M42 25 L38 18 L82 18 L78 25 Z" fill="#3A6EA5" fill-opacity="0.3" stroke="#3A6EA5" stroke-width="2"/>
        <circle cx="60" cy="58" r="16" fill="#3A6EA5" fill-opacity="0.15" stroke="#3A6EA5" stroke-width="2"/>
        <path d="M52 58 L68 58 M60 50 L60 66" stroke="#3A6EA5" stroke-width="2"/>
        <line x1="38" y1="82" x2="82" y2="82" stroke="#3A6EA5" stroke-width="2" stroke-dasharray="3 3"/>
    </svg>""",
    "steel": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <line x1="20" y1="95" x2="95" y2="20" stroke="#3A6EA5" stroke-width="8" stroke-linecap="round"/>
        <line x1="35" y1="105" x2="105" y2="35" stroke="#14213D" stroke-width="8" stroke-linecap="round"/>
        <line x1="25" y1="80" x2="35" y2="90" stroke="#E4572E" stroke-width="2"/>
        <line x1="45" y1="60" x2="55" y2="70" stroke="#E4572E" stroke-width="2"/>
        <line x1="65" y1="40" x2="75" y2="50" stroke="#E4572E" stroke-width="2"/>
        <line x1="85" y1="20" x2="95" y2="30" stroke="#E4572E" stroke-width="2"/>
    </svg>""",
    "tile": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <rect x="22" y="22" width="34" height="34" fill="#F4EAE0" stroke="#14213D" stroke-width="2"/>
        <rect x="64" y="22" width="34" height="34" fill="#EAEFF5" stroke="#14213D" stroke-width="2"/>
        <rect x="22" y="64" width="34" height="34" fill="#EAEFF5" stroke="#14213D" stroke-width="2"/>
        <rect x="64" y="64" width="34" height="34" fill="#F4EAE0" stroke="#14213D" stroke-width="2"/>
        <circle cx="39" cy="39" r="6" fill="#E4572E" fill-opacity="0.3"/>
        <circle cx="81" cy="81" r="6" fill="#3A6EA5" fill-opacity="0.3"/>
    </svg>""",
    "sand": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <path d="M20 95 Q60 30 100 95 Z" fill="#F9F1DC" stroke="#E9A23B" stroke-width="2.5"/>
        <circle cx="45" cy="75" r="2.5" fill="#E9A23B"/>
        <circle cx="58" cy="65" r="3" fill="#E4572E"/>
        <circle cx="70" cy="80" r="2" fill="#14213D"/>
        <circle cx="62" cy="82" r="2.5" fill="#E9A23B"/>
        <circle cx="78" cy="88" r="3" fill="#E4572E"/>
        <circle cx="38" cy="88" r="2" fill="#E9A23B"/>
        <line x1="15" y1="95" x2="105" y2="95" stroke="#14213D" stroke-width="2"/>
    </svg>""",
    "timber": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <rect x="20" y="32" width="80" height="16" rx="2" fill="#EBD9C8" stroke="#8D5B4C" stroke-width="2"/>
        <rect x="20" y="52" width="80" height="16" rx="2" fill="#EBD9C8" stroke="#8D5B4C" stroke-width="2"/>
        <rect x="20" y="72" width="80" height="16" rx="2" fill="#EBD9C8" stroke="#8D5B4C" stroke-width="2"/>
        <ellipse cx="28" cy="40" rx="3" ry="5" fill="#8D5B4C" fill-opacity="0.4"/>
        <line x1="35" y1="40" x2="90" y2="40" stroke="#8D5B4C" stroke-width="1.5" stroke-dasharray="8 4"/>
    </svg>""",
    "pipe": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <rect x="20" y="45" width="80" height="24" rx="4" fill="#EAEFF5" stroke="#3A6EA5" stroke-width="2.5"/>
        <ellipse cx="20" cy="57" rx="6" ry="12" fill="#3A6EA5" fill-opacity="0.3" stroke="#3A6EA5" stroke-width="2"/>
        <ellipse cx="100" cy="57" rx="6" ry="12" fill="#3A6EA5" stroke="#3A6EA5" stroke-width="2"/>
        <line x1="30" y1="57" x2="90" y2="57" stroke="#3A6EA5" stroke-width="2" stroke-dasharray="5 3"/>
    </svg>""",
    "door": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <rect x="32" y="20" width="56" height="80" rx="3" fill="#F4EAE0" stroke="#14213D" stroke-width="2.5"/>
        <rect x="38" y="28" width="44" height="32" fill="#EAEFF5" stroke="#3A6EA5" stroke-width="1.5"/>
        <circle cx="80" cy="65" r="3.5" fill="#E4572E"/>
        <line x1="32" y1="100" x2="88" y2="100" stroke="#14213D" stroke-width="3"/>
    </svg>""",
    "electrical": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <rect x="30" y="25" width="60" height="70" rx="6" fill="#EAEFF5" stroke="#14213D" stroke-width="2.5"/>
        <circle cx="48" cy="45" r="4" fill="#E4572E"/>
        <circle cx="72" cy="45" r="4" fill="#3A6EA5"/>
        <path d="M60 55 L54 68 L66 68 L60 82" stroke="#E9A23B" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>""",
    "paint": """<svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" class="cat-ill">
        <path d="M35 38 L85 38 L80 95 L40 95 Z" fill="#F4EAE0" stroke="#14213D" stroke-width="2.5"/>
        <path d="M30 38 Q60 15 90 38" stroke="#E4572E" stroke-width="2.5" fill="none"/>
        <path d="M44 48 C44 55, 52 55, 52 48 C52 45, 60 45, 60 58 C60 64, 68 64, 68 48" fill="#E4572E" fill-opacity="0.3"/>
        <circle cx="60" cy="72" r="10" fill="#E4572E"/>
    </svg>""",
}

def get_category_svg(category_slug_or_icon):
    """Return inline SVG illustration for category."""
    key = str(category_slug_or_icon).lower()
    for cat_key in CATEGORY_ILLUSTRATIONS:
        if cat_key in key:
            return CATEGORY_ILLUSTRATIONS[cat_key]
    return CATEGORY_ILLUSTRATIONS["brick"]
