"""Render the shared dashboard and generate a self-contained portable snapshot."""
import base64
import json
from pathlib import Path
from terra_semantic import dashboard
from atlas import enhanced

UI = Path(__file__).resolve().parent / 'ui'


def atlas_document():
    """Embed the offline WSDA asset in a separate, sandboxed frame."""
    path = UI.parent/'WallaWalla'/'WallaWalla.html'
    document = path.read_text(encoding='utf-8')
    def change(old, replacement):
        nonlocal document
        if document.count(old) != 1:
            raise ValueError("Expected the original WallaWalla.html map template.")
        document = document.replace(old, replacement, 1)
    change('</head>', '<style>'+(UI/'atlas.css').read_text()+'</style></head>')
    change('new ResizeObserver(resize)', (UI/'atlas.js').read_text()+'new ResizeObserver(resize)')
    change('let vals = filters.map', 'updateMatch(); let vals = filters.map')
    change('!v || v === key(r, i)', """!v || v === key(r, i) ||
          (i === 1 && mixed.checked && r[2].split('/').includes(v))""")
    return document


def render():
    html = (UI/'index.html').read_text()
    css = (UI/'style.css').read_text()
    for font in (UI/'fonts').glob('*.ttf'):
        css = css.replace('fonts/'+font.name, 'data:font/ttf;base64,'+base64.b64encode(font.read_bytes()).decode())
    for marker, text in [('STYLE', css), ('LANDSCAPE', (UI/'landscape.js').read_text()),
                         ('APP', (UI/'app.js').read_text()),
                         ('WORKFLOW', (UI/'workflows.js').read_text()),
                         ('DATA', json.dumps(dashboard()).replace('<', r'\u003c'))]:
        html = html.replace('/*'+marker+'*/', text)
    html = html.replace('/*ATLAS*/', json.dumps(enhanced(atlas_document())).replace('<', r'\u003c'))
    licenses = '\n'.join(p.read_text() for p in sorted((UI/'fonts').glob('*.txt')))
    return html.replace('</head>', '<!--'+licenses.replace('--', '—')+'--></head>')


if __name__ == '__main__':
    Path('TerraOps.html').write_text(render())
