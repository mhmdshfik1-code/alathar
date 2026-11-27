def mark(stroke="#C9A35E", sand="#C9A35E", w=200):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="{w}" height="{w}">
<g fill="none" stroke="{stroke}" stroke-linecap="round" stroke-linejoin="round">
<rect x="46" y="26" width="108" height="9" rx="4.5" fill="{stroke}" stroke="none"/>
<rect x="46" y="165" width="108" height="9" rx="4.5" fill="{stroke}" stroke="none"/>
<path stroke-width="5" d="M60 35 C60 76 95 88 97 100 C95 112 60 124 60 165"/>
<path stroke-width="5" d="M140 35 C140 76 105 88 103 100 C105 112 140 124 140 165"/>
</g>
<path fill="{sand}" opacity="0.55" d="M78 70 Q100 76 122 70 C116 82 104 90 100 96 C96 90 84 82 78 70 Z"/>
<line x1="100" y1="99" x2="100" y2="146" stroke="{sand}" stroke-width="1.6" stroke-dasharray="1.5 4" stroke-linecap="round"/>
<path fill="{sand}" d="M67 162 C76 150 90 143 100 143 C110 143 124 150 133 162 Z"/>
</svg>'''
