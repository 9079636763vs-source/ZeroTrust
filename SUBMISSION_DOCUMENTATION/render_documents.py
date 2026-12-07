"""Render editable Markdown dossiers and the HTML presentation to tagged PDFs."""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
DOCUMENTS = [
    ROOT / "01_Project_Overview" / "Project_Overview.md",
    ROOT / "02_Technical_Architecture" / "Technical_Architecture.md",
    ROOT / "03_Technical_Documentation" / "Technical_Documentation.md",
    ROOT / "04_Testing_and_Evaluation" / "Testing_and_Evaluation.md",
    ROOT / "05_Official_Bronze_Evidence" / "Official_Bronze_Evidence.md",
    ROOT / "06_Installation_and_User_Guide" / "Installation_and_User_Guide.md",
    ROOT / "07_Known_Limitations" / "Known_Limitations.md",
    ROOT / "09_Team_Contributions" / "Team_Contributions.md",
]


def slug(text: str) -> str:
    text = re.sub(r"[`*_]", "", text).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "section"


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)

    def link(match: re.Match[str]) -> str:
        label = match.group(1)
        target = html.escape(match.group(2), quote=True)
        return f'<a href="{target}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    return text


def table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def render_markdown(markdown: str, source_dir: Path) -> tuple[str, list[tuple[int, str, str]]]:
    lines = markdown.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    i = 0
    seen_h1 = False
    seen_meta = False
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            i += 1
            continue
        if line.startswith("# ") and not seen_h1:
            seen_h1 = True
            i += 1
            continue
        if line.startswith("> ") and not seen_meta:
            seen_meta = True
            i += 1
            continue
        if line.startswith("```"):
            code: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append(f'<pre><code>{html.escape(chr(10).join(code))}</code></pre>')
            continue
        if line.startswith("!["):
            match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line)
            if match:
                alt, source = match.groups()
                image_path = (source_dir / source).resolve()
                image_url = image_path.as_uri() if image_path.is_file() else source
                out.append(
                    f'<figure><img src="{html.escape(image_url, quote=True)}" '
                    f'alt="{html.escape(alt, quote=True)}"><figcaption>{inline(alt)}</figcaption></figure>'
                )
                i += 1
                continue
        if line.startswith("|"):
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = table_cells(lines[i])
                if not all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in row):
                    rows.append(row)
                i += 1
            if rows:
                head = "".join(f"<th>{inline(cell)}</th>" for cell in rows[0])
                body = "".join(
                    "<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>"
                    for row in rows[1:]
                )
                out.append(f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>")
            continue
        heading = re.match(r"^(#{2,4})\s+(.+)$", line)
        if heading:
            level = len(heading.group(1))
            label = heading.group(2)
            anchor = slug(label)
            out.append(f'<h{level} id="{anchor}">{inline(label)}</h{level}>')
            if level in (2, 3):
                toc.append((level, label, anchor))
            i += 1
            continue
        if line == "---" or line == "***":
            out.append("<hr>")
            i += 1
            continue
        if line.startswith("> "):
            quoted: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quoted.append(lines[i].strip()[2:])
                i += 1
            out.append(f"<blockquote>{inline(' '.join(quoted))}</blockquote>")
            continue
        if re.match(r"^[-*+]\s+", line):
            items: list[str] = []
            while i < len(lines) and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]).strip())
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ul>")
            continue
        if re.match(r"^\d+[.)]\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+[.)]\s+", "", lines[i]).strip())
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ol>")
            continue
        paragraph = [line]
        i += 1
        while i < len(lines):
            next_line = lines[i].strip()
            if (
                not next_line
                or next_line.startswith(("#", "|", "```", "> ", "!["))
                or re.match(r"^[-*+]\s+|^\d+[.)]\s+", next_line)
                or next_line in ("---", "***")
            ):
                break
            paragraph.append(next_line)
            i += 1
        out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(out), toc


STYLE = r"""
@page{size:A4;margin:18mm 17mm 19mm;@top-left{content:"ZEROTRUST AI  /  COMPETITION SUBMISSION";font:700 8pt Arial;color:#4b617a;letter-spacing:1px;margin-bottom:4mm}@bottom-left{content:"Techfest IIT Bombay × Zscaler  ·  2026–27";font:8pt Arial;color:#718096;margin-top:4mm}@bottom-right{content:"PAGE " counter(page);font:8pt Arial;color:#718096;margin-top:4mm}}
@page:first{margin:0;@top-left{content:none}@bottom-left{content:none}@bottom-right{content:none}}
*{box-sizing:border-box}html{color:#182536;font-family:Arial,Helvetica,sans-serif;font-size:10pt;line-height:1.48}body{margin:0}a{color:#087e8b;text-decoration:none}h2{font-size:19pt;line-height:1.2;color:#102b46;margin:22pt 0 8pt;border-bottom:2px solid #d9e5ef;padding-bottom:5pt;break-after:avoid}h3{font-size:13pt;color:#174d68;margin:15pt 0 5pt;break-after:avoid}h4{font-size:11pt;color:#174d68;margin:12pt 0 4pt;break-after:avoid}p{margin:5pt 0 8pt}ul,ol{margin:5pt 0 10pt;padding-left:22pt}li{padding:1.5pt 0}strong{color:#122f4c}code{font-family:Consolas,'Courier New',monospace;color:#075985;background:#edf4f8;padding:1pt 3pt;border-radius:3px;font-size:9pt}pre{background:#10243a;color:#e7f0fa;padding:10pt 12pt;border-radius:6pt;white-space:pre-wrap;overflow-wrap:anywhere;font:8pt/1.38 Consolas,'Courier New',monospace;break-inside:avoid}pre code{color:inherit;background:none;padding:0}table{width:100%;border-collapse:collapse;margin:8pt 0 13pt;font-size:8.6pt;break-inside:auto}thead{display:table-header-group}tr{break-inside:avoid}th{background:#12334e;color:#fff;text-align:left;font-weight:700;padding:6pt 7pt;border:1px solid #d0dce6}td{padding:5pt 7pt;border:1px solid #d0dce6;vertical-align:top}tbody tr:nth-child(even){background:#f2f6f9}blockquote{margin:8pt 0;padding:8pt 12pt;border-left:3px solid #15a6a1;background:#edf7f7;color:#496071}hr{border:0;border-top:1px solid #cbd7e2;margin:12pt 0}figure{margin:10pt 0;text-align:center;break-inside:avoid}figure img{max-width:100%;max-height:220mm}figcaption{font-size:8pt;color:#60738a;margin-top:4pt}.cover{height:297mm;padding:26mm 23mm 22mm;background:linear-gradient(145deg,#081827 0%,#123b59 58%,#087e8b 100%);color:#f1f7fb;display:flex;flex-direction:column;justify-content:space-between;page-break-after:always}.cover-mark{font-size:10pt;font-weight:bold;letter-spacing:2px;color:#74e2d4;text-transform:uppercase}.cover-main{margin-top:20mm}.cover h1{font-size:33pt;line-height:1.1;margin:0 0 14pt;color:#fff;max-width:165mm}.cover-sub{font-size:15pt;line-height:1.42;color:#ccdeeb;max-width:160mm}.cover-rule{width:35mm;border-top:4px solid #42d6c4;margin:0 0 14pt}.cover-meta{font-size:10pt;line-height:1.7;color:#bad0df}.cover-foot{font-size:8pt;color:#a7c0d2}.toc{page-break-after:always}.toc h2{margin-top:0}.toc ul{list-style:none;padding:0}.toc li{border-bottom:1px dotted #bdcbd7;padding:7pt 3pt}.toc li.level3{padding-left:18pt;font-size:9pt;color:#52677e}.smallnote{font-size:8pt;color:#65778a}
"""


def wrap_document(markdown_path: Path) -> str:
    markdown = markdown_path.read_text(encoding="utf-8")
    title_match = re.search(r"^#\s+(.+)$", markdown, re.M)
    title = title_match.group(1).strip() if title_match else markdown_path.stem.replace("_", " ")
    rendered, toc = render_markdown(markdown, markdown_path.parent)
    toc_html = "".join(
        f'<li class="level{level}"><a href="#{anchor}">{inline(label)}</a></li>'
        for level, label, anchor in toc
    )
    doc_number = markdown_path.parent.name.split("_", 1)[0]
    cover = f"""<section class="cover"><div class="cover-mark">ZeroTrust AI · Technical Submission</div>
    <div class="cover-main"><div class="cover-rule"></div><h1>{html.escape(title)}</h1>
    <div class="cover-sub">Securing the Agentic Enterprise<br>Techfest IIT Bombay × Zscaler · 2026–27</div>
    </div><div class="cover-meta">DOCUMENT {html.escape(doc_number)}<br>Prepared 7 December 2026<br>Evidence-led project documentation</div>
    <div class="cover-foot">Competition prototype · simulated enterprise identities, tools, and data</div></section>"""
    toc_section = f'<section class="toc"><h2>Contents</h2><ul>{toc_html}</ul></section>'
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<title>{html.escape(title)}</title><style>{STYLE}</style></head>'
        f'<body>{cover}{toc_section}<main>{rendered}</main></body></html>'
    )


def render_pdf(html_text: str, html_path: Path, pdf_path: Path, profile: Path) -> None:
    html_path.write_text(html_text, encoding="utf-8")
    command = [
        str(CHROME),
        "--headless=new",
        "--disable-gpu",
        "--disable-extensions",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-sandbox",
        f"--user-data-dir={profile}",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if result.returncode != 0 or not pdf_path.is_file():
        raise RuntimeError(f"Chrome PDF rendering failed for {pdf_path.name}: {result.stderr[-1200:]}")


def main() -> None:
    if not CHROME.is_file():
        raise SystemExit(f"Chrome not found at expected path: {CHROME}")
    with tempfile.TemporaryDirectory(prefix="zt-doc-render-", dir=ROOT) as temporary:
        temp_root = Path(temporary)
        for index, markdown_path in enumerate(DOCUMENTS):
            pdf_path = markdown_path.with_suffix(".pdf")
            html_path = temp_root / f"document-{index + 1}.html"
            profile = temp_root / f"profile-{index + 1}"
            render_pdf(wrap_document(markdown_path), html_path, pdf_path, profile)
            data = pdf_path.read_bytes()
            if not data.startswith(b"%PDF-") or len(data) < 5000:
                raise RuntimeError(f"PDF failed basic readability checks: {pdf_path}")
            page_count = len(re.findall(rb"/Type\s*/Page\b", data))
            print(f"{pdf_path.relative_to(ROOT)}: {len(data):,} bytes, {page_count or 'unknown'} pages")

        deck = ROOT / "08_Demo_Presentation" / "Demo_Presentation.html"
        deck_pdf = deck.with_suffix(".pdf")
        render_pdf(deck.read_text(encoding="utf-8"), temp_root / "deck.html", deck_pdf, temp_root / "profile-deck")
        data = deck_pdf.read_bytes()
        if not data.startswith(b"%PDF-") or len(data) < 5000:
            raise RuntimeError("Presentation PDF failed basic readability checks")
        page_count = len(re.findall(rb"/Type\s*/Page\b", data))
        print(f"{deck_pdf.relative_to(ROOT)}: {len(data):,} bytes, {page_count or 'unknown'} pages")


if __name__ == "__main__":
    main()
