#!/usr/bin/env python3
"""Build PAV-Infra-Brochure.html: one self-contained file (CSS, fonts and images inlined).

Run from anywhere:  python3 brochure/tools/build_standalone.py
"""
import base64, mimetypes, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIME = {".woff2": "font/woff2", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".png": "image/png"}


def data_uri(path: Path) -> str:
    mime = MIME.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def inline_css_urls(css: str, base: Path) -> str:
    def repl(m):
        ref = m.group(1).strip("'\"")
        return f"url({data_uri(base / ref)})" if not ref.startswith(("data:", "http")) else m.group(0)
    return re.sub(r"url\(([^)]+)\)", repl, css)


def main() -> None:
    html = (ROOT / "index.html").read_text(encoding="utf-8")

    fonts = inline_css_urls((ROOT / "assets/fonts.css").read_text(), ROOT / "assets")
    css = (ROOT / "brochure.css").read_text()
    html = html.replace('<link rel="stylesheet" href="assets/fonts.css">', f"<style>{fonts}</style>")
    html = html.replace('<link rel="stylesheet" href="brochure.css">', f"<style>{css}</style>")
    html = re.sub(r'  <link rel="preload"[^\n]*\n', "", html)

    # every local asset referenced in src/href becomes a data URI (each file once per use)
    cache: dict[str, str] = {}
    def asset(m):
        ref = m.group(2)
        if ref not in cache:
            cache[ref] = data_uri(ROOT / ref)
        return f'{m.group(1)}="{cache[ref]}"'
    html = re.sub(r'(src|href)="(assets/[^"]+)"', asset, html)

    # standalone: the HTML button saves this very document; the PDF button is dropped
    html = re.sub(r'\s*<a class="btn btn--ghost"[^\n]*</a>', "", html)
    html = html.replace(
        '<a class="btn" href="PAV-Infra-Brochure.html" download data-dl="html">',
        '<a class="btn" href="#" id="save-html">',
    )
    html = html.replace(
        "</script>\n</body>",
        """  document.getElementById('save-html').addEventListener('click', function (e) {
    e.preventDefault();
    var blob = new Blob(['<!doctype html>\\n' + document.documentElement.outerHTML], { type: 'text/html' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'PAV-Infra-Brochure.html';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  });
</script>
</body>""",
    )
    out = ROOT / "PAV-Infra-Brochure.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
