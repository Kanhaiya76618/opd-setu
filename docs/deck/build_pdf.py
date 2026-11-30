"""Render DECK.md to OPD_Setu_deck.pdf (text-based, 16:9) via headless Chrome.

Run from the repo root: uv run --with markdown python docs/deck/build_pdf.py

Directives inside a slide (HTML comments, invisible on GitHub):
  <!-- visual: name -->           inline docs/deck/visuals/name.svg (text stays selectable)
  <!-- visual: shot:file.png -->  embed docs/images/file.png
  <!-- col -->                    everything after it goes in a right-hand column
"""
import base64, re, subprocess, tempfile
from pathlib import Path
import markdown

HERE = Path(__file__).parent
VISUALS = HERE / "visuals"
IMAGES = HERE.parent / "images"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

subprocess.run(["python3", str(VISUALS / "make_visuals.py")], check=True, capture_output=True)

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
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; color: #12263a; background: #fff; }
.slide { width: 1280px; height: 720px; padding: 40px 64px 40px 72px; position: relative; overflow: hidden;
  page-break-after: always; break-after: page; background: #fff; display: flex; flex-direction: column; }
.slide::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 14px; background: #0b7a75; }
.slide.title { background: #0b3b4a; color: #fff; }
.slide.title::before { background: #f2b134; }
.kicker { font-size: 14px; letter-spacing: .12em; text-transform: uppercase; color: #0b7a75; font-weight: 700; }
.title .kicker { color: #f2b134 }
h2 { font-size: 34px; line-height: 1.15; margin: 4px 0 12px; font-weight: 800; }
.title h2 { font-size: 72px; margin-top: 70px }
.content { font-size: 19px; line-height: 1.36; flex: 1; min-height: 0; }
.content p { margin: 0 0 8px }
.content ul, .content ol { margin: 0 0 6px; padding-left: 24px }
.content li { margin: 0 0 5px }
.content li ul { margin-top: 3px }
.content li li { margin-bottom: 1px }
.content strong { color: #0b5f5b }
.title .content strong { color: #f2b134 }
.title .content { font-size: 25px }
.cols { display: flex; gap: 36px; align-items: flex-start; }
.cols > .left { flex: 1 1 0; min-width: 0 }
.cols > .right { flex: 0 0 auto; max-width: 50%; }
.wide .cols > .right { flex: 1 1 0; max-width: none }
.viz { display: block; max-width: 100%; height: auto; margin: 4px 0 10px; }
.shot { display: block; width: 300px; height: 470px; object-fit: cover; object-position: top; border-radius: 26px; border: 7px solid #12263a; margin: -20px 30px 0 0; box-shadow: 0 10px 30px rgba(0,0,0,.35); }
.wide .right .viz { width: 100% }
table { border-collapse: collapse; width: 100%; font-size: 15px; margin: 4px 0 10px; line-height: 1.25 }
th { background: #0b7a75; color: #fff; text-align: left; padding: 5px 8px }
td { border-bottom: 1px solid #d5e0e6; padding: 4px 8px; vertical-align: top }
tr:nth-child(even) td { background: #f2f7f8 }
code { font-family: Menlo, monospace; font-size: .88em }
.num { position: absolute; right: 40px; bottom: 16px; font-size: 13px; color: #7a8c99 }
.title .num { color: #9bb }
.dense .content { font-size: 16px; line-height: 1.3 }
.dense .content li { margin-bottom: 3px }
.steps .content ol { display: grid; grid-template-columns: 1fr 1fr; column-gap: 32px; font-size: 17px; line-height: 1.32 }
.roomy .content { font-size: 22px; line-height: 1.4 } .roomy .content li { margin-bottom: 10px }
.mid .content { font-size: 18px; line-height: 1.34 }
.mid table { font-size: 16px }
.steps.mid .content ol { font-size: 18px }
.deps table { font-size: 14px; margin-bottom: 6px } .deps td, .deps th { padding: 3px 7px }
.deps .content ul { font-size: 15px }
.tight .content table { font-size: 14.5px }
.sources .right table { font-size: 13.5px; line-height: 1.22 } .sources .right td, .sources .right th { padding: 2px 5px }
.sources .right { font-size: 15px }
.sources a { color: #0b5f5b; word-break: break-all }
"""
CLASSES = {2: "wide", 3: "steps dense", 4: "dense", 5: "roomy", 6: "wide", 7: "deps dense", 8: "mid wide", 9: "steps mid",
           10: "sources mid wide"}


def visual(name):
    if name.startswith("shot:"):
        data = base64.b64encode((IMAGES / name[5:]).read_bytes()).decode()
        return f'<img class="shot" alt="OPD Setu kiosk: token screen" src="data:image/png;base64,{data}">'
    return (VISUALS / f"{name}.svg").read_text()


def render(md):
    vis = {}
    def keep(m):
        key = f"VISUAL{len(vis)}X"
        vis[key] = visual(m.group(1).strip())
        return f"\n\n{key}\n\n"
    md = re.sub(r"<!--\s*visual:\s*(.+?)\s*-->", keep, md)
    md = re.sub(r'^  (- )', r'    \1', md, flags=re.M)
    out = markdown.markdown(md, extensions=["tables", "fenced_code"])
    for key, v in vis.items():
        out = out.replace(f"<p>{key}</p>", v)
    return out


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
    parts = re.split(r"\n\s*<!--\s*col\s*-->\s*\n", body)
    if len(parts) == 2:
        inner = f'<div class="cols"><div class="left">{render(parts[0])}</div><div class="right">{render(parts[1])}</div></div>'
    else:
        inner = render(body)
    cls = "slide title" if n == 1 else "slide " + CLASSES.get(n, "")
    html.append(f'<section class="{cls}"><div class="kicker">{kicker}</div><h2>{title}</h2>'
                f'<div class="content">{inner}</div><div class="num">OPD Setu | {n}/{len(slides)}</div></section>')
out_html = Path(tempfile.mkdtemp()) / "deck.html"
out_html.write_text("\n".join(html))
pdf = HERE / "OPD_Setu_deck.pdf"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}", out_html.as_uri()], check=True, capture_output=True)
print(pdf, pdf.stat().st_size)
