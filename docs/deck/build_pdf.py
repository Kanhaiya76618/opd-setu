"""Render DECK.md to OPD_Setu_deck.pdf (text-based, 16:9) via headless Chrome.

Run from the repo root: uv run --with markdown python docs/deck/build_pdf.py
"""
import re, subprocess, tempfile
from pathlib import Path
import markdown

HERE = Path(__file__).parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
text = (HERE / "DECK.md").read_text()
slides = []
for p in re.split(r"\n---\n", text)[1:]:
    p = p.strip()
    m = re.match(r"## Slide (\d+)\.\s*(.+)", p)
    if not m:
        continue
    body = re.split(r"\nNotes:", p[m.end():])[0].strip()
    slides.append((int(m.group(1)), m.group(2).strip(), body))

CSS = """
@page { size: 1280px 720px; margin: 0 }
* { box-sizing: border-box }
html, body { margin: 0; padding: 0 }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; color: #12263a; }
.slide { width: 1280px; height: 720px; padding: 52px 72px 48px; position: relative; overflow: hidden;
  page-break-after: always; break-after: page; background: #fff; }
.slide::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 14px; background: #0b7a75; }
.slide.title { background: #0b3b4a; color: #fff; }
.slide.title::before { background: #f2b134; }
.kicker { font-size: 15px; letter-spacing: .12em; text-transform: uppercase; color: #0b7a75; font-weight: 700; }
.title .kicker { color: #f2b134 }
h2 { font-size: 40px; line-height: 1.15; margin: 6px 0 18px; font-weight: 800; }
.title h2 { font-size: 72px; margin-top: 80px }
.content { font-size: 25px; line-height: 1.4; }
.content p { margin: 0 0 10px }
.content ul, .content ol { margin: 0 0 8px; padding-left: 26px }
.content li { margin: 0 0 7px }
.content strong { color: #0b5f5b }
.title .content strong { color: #f2b134 }
.title .content { font-size: 26px }
table { border-collapse: collapse; width: 100%; font-size: 19px; margin: 8px 0 12px; line-height: 1.28 }
th { background: #0b7a75; color: #fff; text-align: left; padding: 7px 10px }
td { border-bottom: 1px solid #d5e0e6; padding: 6px 10px; vertical-align: top }
tr:nth-child(even) td { background: #f2f7f8 }
pre { background: #eef4f6; padding: 12px 16px; border-radius: 8px; font-size: 19px; line-height: 1.4; margin: 4px 0 12px; white-space: pre-wrap }
code { font-family: Menlo, monospace; font-size: .9em }
.num { position: absolute; right: 40px; bottom: 22px; font-size: 13px; color: #7a8c99 }
.title .num { color: #9bb }
.sources .content { font-size: 18px }
.sources table { font-size: 15px; line-height: 1.25; margin: 4px 0 10px }
.sources td, .sources th { padding: 4px 8px }
.sources a { color: #0b5f5b; word-break: break-all }
"""
html = ["<!doctype html><meta charset=utf-8><title>OPD Setu deck</title><style>" + CSS + "</style>"]
for n, title, body in slides:
    kicker = "Scaler x Wispr Flow | Healthcare access"
    m = re.match(r"\*\*Section:\s*([^.]+)\.\*\*\s*", body)
    if m:
        kicker = m.group(1)
        body = body[m.end():].strip()
    if n == 1:
        title = "OPD Setu"
        body = re.sub(r"^\*\*OPD Setu\*\*\n", "", body)
        body = re.sub(r"^Scaler x Wispr.*\n", "", body, flags=re.M)
    body = re.sub(r'^  (- )', r'    \1', body, flags=re.M)
    inner = markdown.markdown(body, extensions=["tables", "fenced_code"])
    cls = "slide title" if n == 1 else "slide sources" if title == "Sources" else "slide"
    html.append(f'<section class="{cls}"><div class="kicker">{kicker}</div><h2>{title}</h2>'
                f'<div class="content">{inner}</div><div class="num">OPD Setu | {n}/{len(slides)}</div></section>')
out_html = Path(tempfile.mkdtemp()) / "deck.html"
out_html.write_text("\n".join(html))
pdf = HERE / "OPD_Setu_deck.pdf"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}", out_html.as_uri()], check=True, capture_output=True)
print(pdf, pdf.stat().st_size)
