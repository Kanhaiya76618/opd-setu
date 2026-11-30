"""Generate the deck's inline SVG visuals (real <text>, no raster).

Run from the repo root:  python3 docs/deck/visuals/make_visuals.py
build_pdf.py inlines the resulting .svg files into the slides.

Colours follow a validated two-slot categorical pair (rules = blue, LLM = orange,
plus a dashed outline as the non-colour cue). Numbers come only from sources already
cited in docs/research/clinical_civic_evidence.md.
"""
from pathlib import Path

OUT = Path(__file__).parent
FONT = "-apple-system, 'Helvetica Neue', Arial, sans-serif"
INK, INK2, MUTED, HAIR = "#12263a", "#4a5a68", "#6b7b88", "#d5e0e6"
TEAL, NAVY, GOLD = "#0b7a75", "#0b3b4a", "#f2b134"
RULES, LLM = "#2a78d6", "#eb6834"          # validated pair (CVD dE 24.7)
RULES_T, LLM_T = "#eaf2fc", "#fdf0ea"        # tints for box fills
CRIT, CRIT_T = "#d03b3b", "#fbeaea"
KEYLESS_T = "#e6f3f2"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(w, h, body, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t d" font-family="{FONT}" class="viz">'
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
            '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker>'
            f'<pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<rect width="7" height="7" fill="{RULES_T}"/><line x1="0" y1="0" x2="0" y2="7" stroke="{RULES}" stroke-width="3"/></pattern>'
            f'</defs><rect width="{w}" height="{h}" fill="#fff"/>{body}</svg>\n')


def text(x, y, s, size=14, fill=INK, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{esc(s)}</text>')


# ---- icons: simple 24x24 stroke drawings, placed with translate/scale ----
ICONS = {
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3M8.5 21h7"/>',
    "readback": '<path d="M4 5h16v10H10l-4 4v-4H4z"/><path d="M8.5 10l2.5 2.5 4.5-5"/>',
    "alert": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
    "route": '<path d="M12 3v18M12 5h7l2 2.5-2 2.5h-7M12 12H5l-2 2.5 2 2.5h7"/>',
    "token": '<path d="M3 7h18v3a2 2 0 0 0 0 4v3H3v-3a2 2 0 0 0 0-4z"/><path d="M14 7v10" stroke-dasharray="2 2"/>',
    "summary": '<path d="M6 3h9l4 4v14H6z"/><path d="M9 10h7M9 14h7M9 18h4"/>',
    "teach": '<path d="M3 5h11v7H8l-3 3v-3H3z"/><path d="M21 10h-4v6h-2v3l-3-3h-1"/><path d="M17 10V9"/>',
    "access": '<path d="M7 5h10M7 9h10M9 5c4 0 4 8 0 8H8l7 7"/>',
}


def icon(name, x, y, size, color):
    s = size / 24
    return (f'<g transform="translate({x},{y}) scale({s})" fill="none" stroke="{color}" '
            f'stroke-width="{2 / s * 0.9 if s < 1 else 2}" stroke-linecap="round" stroke-linejoin="round">'
            f'{ICONS[name]}</g>')


def journey():
    w, h = 1136, 196
    steps = [("mic", "Speak", "Tamil or Hindi"), ("readback", "Read-back", "one-word fix"),
             ("alert", "Red-flag check", "rules only"), ("route", "Route to 1", "of 8 OPDs"),
             ("token", "Token", "e.g. DN-012 / Room 4"), ("summary", "Doctor summary", "one English screen"),
             ("teach", "Teach-back", "dose timing checked"), ("access", "Paying for care", "& feedback")]
    n = len(steps)
    pitch = w / n
    cy = 44
    b = []
    for i in range(n - 1):
        x1 = pitch * i + pitch / 2 + 34
        x2 = pitch * (i + 1) + pitch / 2 - 36
        b.append(f'<line x1="{x1:.1f}" y1="{cy}" x2="{x2:.1f}" y2="{cy}" stroke="{MUTED}" stroke-width="2" marker-end="url(#arr)"/>')
    for i, (ic, a, c) in enumerate(steps):
        cx = pitch * i + pitch / 2
        red = ic == "alert"
        col = CRIT if red else TEAL
        fill = CRIT_T if red else KEYLESS_T
        b.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="30" fill="{fill}" stroke="{col}" stroke-width="2"/>')
        b.append(icon(ic, cx - 15, cy - 15, 30, col))
        b.append(f'<circle cx="{cx + 24:.1f}" cy="{cy - 24}" r="10" fill="{NAVY}"/>')
        b.append(text(f"{cx + 24:.1f}", cy - 20, str(i + 1), 12, "#fff", 700, "middle"))
        b.append(text(f"{cx:.1f}", cy + 52, a, 15.5, INK, 700, "middle"))
        b.append(text(f"{cx:.1f}", cy + 71, c, 13.5, INK2, 400, "middle"))
    # emergency branch under step 3
    cx = pitch * 2 + pitch / 2
    b.append(f'<line x1="{cx:.1f}" y1="{cy + 80}" x2="{cx:.1f}" y2="{cy + 106}" stroke="{CRIT}" stroke-width="2" marker-end="url(#arr)"/>')
    b.append(f'<rect x="{cx - 150:.1f}" y="{cy + 110}" width="300" height="38" rx="8" fill="{CRIT_T}" stroke="{CRIT}" stroke-width="1.5"/>')
    b.append(icon("alert", cx - 140, cy + 119, 20, CRIT))
    b.append(text(f"{cx + 12:.1f}", cy + 134, "Danger sign: stop, “Go to Counter 1 now”", 13, CRIT, 700, "middle"))
    # access caption under step 8
    cx = pitch * 7 + pitch / 2
    b.append(text(f"{cx - 66:.1f}", cy + 128, "Scheme eligibility and a spoken", 12.5, INK2, 400, "end"))
    b.append(text(f"{cx - 66:.1f}", cy + 145, "grievance: access does not stop at the token", 12.5, INK2, 400, "end"))
    return svg(w, h, "".join(b), "Paati's visit, step by step",
               "Eight steps: speak, read-back, red-flag check, route to one of 8 OPDs, token, doctor summary, "
               "teach-back, paying for care and feedback. A danger sign at step 3 stops intake and sends her to Counter 1.")


def orchestration():
    w, h = 1136, 392
    agents_l = [("Intake agent", "symptoms, duration, medicines", "Rules + LLM if key set", "llm"),
                ("Red-flag gate", "emergency stop", "Rules only", "rules"),
                ("Follow-up planner", "next question, max 5", "Rules", "rules"),
                ("Triage agent", "1 of 8 OPDs; disagreement → review", "Rules + LLM", "llm")]
    agents_r = [("Summary agent", "one English screen with evidence", "Template + LLM wording", "llm"),
                ("Interpreter agent", "consult captions and speech", "Needs key; else templates", "llm"),
                ("Teach-back agent", "checks dose timing", "Rules only", "rules"),
                ("Access agent (schemes, feedback)", "scheme eligibility, grievance completeness", "Rules + LLM wording", "llm")]
    bw, bh, gap, top = 340, 66, 8, 38
    hub_x, hub_w = 418, 300
    b = [f'<rect x="0" y="0" width="{w}" height="28" rx="6" fill="{NAVY}"/>',
         text(w / 2, 19, "Agents listen and propose. Rules decide. The doctor approves.", 15, "#fff", 700, "middle")]
    hub_y, hub_h = top + 20, 4 * bh + 3 * gap - 40
    for side, agents in (("l", agents_l), ("r", agents_r)):
        x = 0 if side == "l" else w - bw
        for i, (name, job, by, kind) in enumerate(agents):
            y = top + i * (bh + gap)
            col, tint = (RULES, RULES_T) if kind == "rules" else (LLM, LLM_T)
            dash = '' if kind == "rules" else ' stroke-dasharray="6 4"'
            b.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8" fill="{tint}" stroke="{col}" stroke-width="2"{dash}/>')
            b.append(text(x + 12, y + 22, name, 15, INK, 700))
            b.append(text(x + 12, y + 42, job, 13, INK2))
            b.append(f'<circle cx="{x + 17}" cy="{y + 54}" r="4.5" fill="{col}"/>')
            b.append(text(x + 27, y + 58, "Decided by: " + by, 12.5, INK, 600))
            # connector to hub
            ax = x + bw if side == "l" else x
            hx = hub_x if side == "l" else hub_x + hub_w
            hy = hub_y + 18 + i * (hub_h - 36) / 3
            b.append(f'<path d="M{ax},{y + bh / 2} L{hx},{hy:.0f}" stroke="{MUTED}" stroke-width="1.5" fill="none" marker-end="url(#arr)"/>')
    b.append(f'<rect x="{hub_x}" y="{hub_y}" width="{hub_w}" height="{hub_h}" rx="12" fill="{NAVY}"/>')
    lines = [("Deterministic orchestrator", 17, 700, "#fff"), ("plain code owns:", 13, 400, "#cfe3e8"),
             ("stage order · red flags", 14, 600, "#fff"), ("follow-up order · numbers, durations", 14, 600, "#fff"),
             ("teach-back pass / fail", 14, 600, "#fff"), ("4 s timeout + rules fallback per model call", 12.5, 400, GOLD),
             ("trace event for every step", 12.5, 400, GOLD)]
    yy = hub_y + 34
    for s, sz, wt, c in lines:
        b.append(text(hub_x + hub_w / 2, yy, s, sz, c, wt, "middle"))
        yy += 25 if sz >= 14 else 22
    # doctor approval
    dy = top + 4 * (bh + gap) + 6
    b.append(f'<line x1="{hub_x + hub_w / 2}" y1="{hub_y + hub_h}" x2="{hub_x + hub_w / 2}" y2="{dy - 2}" stroke="{MUTED}" stroke-width="2" marker-end="url(#arr)"/>')
    b.append(f'<rect x="{hub_x}" y="{dy}" width="{hub_w}" height="34" rx="8" fill="{KEYLESS_T}" stroke="{TEAL}" stroke-width="2"/>')
    b.append(text(hub_x + hub_w / 2, dy + 22, "Doctor approves summary and prescription", 14, INK, 700, "middle"))
    # legend
    ly = dy + 20
    b.append(f'<rect x="0" y="{ly - 11}" width="28" height="16" rx="4" fill="{RULES_T}" stroke="{RULES}" stroke-width="2"/>')
    b.append(text(36, ly + 2, "Rules decide (solid)", 13, INK))
    b.append(f'<rect x="180" y="{ly - 11}" width="28" height="16" rx="4" fill="{LLM_T}" stroke="{LLM}" stroke-width="2" stroke-dasharray="6 4"/>')
    b.append(text(216, ly + 2, "LLM may help (dashed)", 13, INK))
    b.append(text(w, ly + 2, "An LLM can add a red flag. It can never remove one.", 13, INK, 700, "end"))
    return svg(w, h, "".join(b), "Multi-agent orchestration",
               "Eight agents around a deterministic orchestrator. Red-flag gate, follow-up planner and teach-back agent "
               "are rules only; intake, triage, summary, interpreter and access agents may use an LLM. The doctor approves.")


def ageing():
    w, h = 420, 380
    x0, y0, pw, ph = 54, 64, 340, 250   # plot box
    vmax = 400
    b = [text(0, 18, "Indians aged 60 or over", 16, INK, 700),
         text(0, 38, "millions; 2050 is a projection", 13, INK2)]
    for v in (0, 100, 200, 300, 400):
        y = y0 + ph - v / vmax * ph
        b.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + pw}" y2="{y:.1f}" stroke="{"#c3c2b7" if v == 0 else "#e6ebee"}" stroke-width="1"/>')
        b.append(text(x0 - 8, y + 4, str(v), 12, MUTED, 400, "end"))
    bars = [("2022", 149, "about 10.5% of people", False), ("2050 (projected)", 347, "about 20.8% of people", True)]
    bw = 96
    for i, (lab, v, share, proj) in enumerate(bars):
        cx = x0 + pw * (0.28 + 0.46 * i)
        top = y0 + ph - v / vmax * ph
        hgt = y0 + ph - top
        fill = "url(#hatch)" if proj else RULES
        b.append(f'<path d="M{cx - bw / 2},{y0 + ph} V{top + 4} a4,4 0 0 1 4,-4 H{cx + bw / 2 - 4} a4,4 0 0 1 4,4 V{y0 + ph} z" '
                 f'fill="{fill}" stroke="{RULES}" stroke-width="{1.5 if proj else 0}"><title>{lab}: {v} million</title></path>')
        b.append(text(cx, top - 26, f"{v} million", 16, INK, 700, "middle"))
        b.append(text(cx, top - 9, share, 12, INK2, 400, "middle"))
        b.append(text(cx, y0 + ph + 20, lab, 13, INK, 600, "middle"))
    b.append(text(0, h - 8, "Source: UNFPA and IIPS, India Ageing Report 2023", 12, MUTED))
    return svg(w, h, "".join(b), "Indians aged 60 or over",
               "Bar chart: about 149 million in 2022 (about 10.5% of the population) rising to a projected "
               "347 million in 2050 (about 20.8%). Source: UNFPA and IIPS, India Ageing Report 2023.")


def waits():
    w, h = 440, 300
    x0, pw = 80, 260
    vmax = 100
    b = [text(0, 18, "Minutes spent at one OPD visit", 16, INK, 700),
         text(0, 37, "single-site studies, not national averages", 12.5, INK2)]
    # legend
    b.append(f'<rect x="0" y="50" width="14" height="14" rx="3" fill="{RULES}"/>')
    b.append(text(20, 62, "Waiting", 13, INK))
    b.append(f'<rect x="90" y="50" width="14" height="14" rx="3" fill="{LLM}"/>')
    b.append(text(110, 62, "With the doctor", 13, INK))
    rows = [("Kolkata", 98.6, 6.5), ("Pune", 59, 6.9)]
    y = 92
    for site, wait, cons in rows:
        b.append(text(x0 - 10, y + 26, site, 14, INK, 700, "end"))
        for j, (v, col, lab) in enumerate(((wait, RULES, f"about {round(wait)} min"), (cons, LLM, f"{cons} min"))):
            yy = y + j * 30
            bwid = v / vmax * pw
            b.append(f'<path d="M{x0},{yy} H{x0 + bwid - 4:.1f} a4,4 0 0 1 4,4 V{yy + 18} a4,4 0 0 1 -4,4 H{x0} z" fill="{col}"><title>{site}: {lab}</title></path>')
            b.append(text(f"{x0 + bwid + 6:.1f}", yy + 16, lab, 13, INK, 600))
        y += 80
    b.append(f'<line x1="{x0}" y1="86" x2="{x0}" y2="{y - 14}" stroke="#c3c2b7" stroke-width="1"/>')
    b.append(text(0, h - 26, "Sources: Kolkata medical college (IJCM 2024); Pune,", 12, MUTED))
    b.append(text(0, h - 10, "Sassoon General Hospital (BVMJ 2023). Secondary reports.", 12, MUTED))
    return svg(w, h, "".join(b), "Wait versus consultation time",
               "Kolkata: about 99 minutes waiting for a 6.5-minute consultation. Pune: about 59 minutes for 6.9 minutes.")


def fallbacks():
    w, h = 1136, 168
    lanes = [("Speech to text", [("Sarvam STT", True), ("Browser Web Speech", False), ("Typed input, samples", False)]),
             ("Text to speech", [("Sarvam TTS", True), ("Piper offline voices", False), ("Browser voices", False)]),
             ("Language model", [("Gemini / OpenAI / Sarvam", True), ("Rules lexicon + templates", False)])]
    lx, bw, bh, gap = 150, 232, 34, 46
    # keyless band
    band_x = lx + bw + gap - 14
    b = [f'<rect x="{band_x}" y="0" width="{w - band_x}" height="{h - 4}" rx="10" fill="{KEYLESS_T}" stroke="{TEAL}" stroke-width="1.5"/>',
         text(band_x + 14, 22, "Works with no keys", 15, TEAL, 700),
         text(band_x + 170, 22, "the full flow runs on these alone", 13, INK2),
         text(lx, 22, "Optional, needs a key", 13, INK2, 600)]
    for i, (lane, nodes) in enumerate(lanes):
        y = 38 + i * (bh + 10)
        b.append(text(0, y + 22, lane, 14, INK, 700))
        for j, (name, keyed) in enumerate(nodes):
            x = lx + j * (bw + gap)
            if keyed:
                b.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="7" fill="#fff" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="6 4"/>')
            else:
                b.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="7" fill="#fff" stroke="{TEAL}" stroke-width="2"/>')
            b.append(text(x + bw / 2, y + 22, name, 14, INK, 600 if not keyed else 400, "middle"))
            if j < len(nodes) - 1:
                b.append(f'<line x1="{x + bw + 4}" y1="{y + bh / 2}" x2="{x + bw + gap - 4}" y2="{y + bh / 2}" stroke="{MUTED}" stroke-width="2" marker-end="url(#arr)"/>')
        if len(nodes) < 3:
            x = lx + 2 * (bw + gap)
            b.append(text(x + 4, y + 22, "provider is a swappable interface", 13, INK2))
    return svg(w, h, "".join(b), "Dependencies and fallbacks",
               "Speech to text: Sarvam, then browser speech, then typed input. Text to speech: Sarvam, then Piper offline "
               "voices, then browser voices. Language model: Gemini, OpenAI or Sarvam, then rules and templates. "
               "Everything after the first box works with no keys.")


def timeline():
    w, h = 1136, 172
    x0, pw = 110, 820   # months 0..12 over pw, then open-ended sustain
    m = lambda v: x0 + v / 12 * pw
    rows = [("Pilot", 0, 3, "1 OPD, supervised lane"), ("Expand", 3, 9, "Hindi, WhatsApp, 8 OPDs reviewed"),
            ("Integrate", 6, 12, "ABHA, HMIS, real connectors"), ("Sustain", 12, 15.6, "")]
    b = []
    for v in (0, 3, 6, 9, 12):
        b.append(f'<line x1="{m(v):.1f}" y1="8" x2="{m(v):.1f}" y2="{h - 22}" stroke="#e6ebee" stroke-width="1"/>')
        b.append(text(f"{m(v):.1f}", h - 6, f"month {v}", 13, MUTED, 400, "middle"))
    for i, (lab, a, z, note) in enumerate(rows):
        y = 8 + i * 34
        b.append(text(x0 - 12, y + 19, lab, 15, INK, 700, "end"))
        x1, x2 = m(a), m(z)
        if lab == "Sustain":
            b.append(f'<path d="M{x1},{y} H{x2} l14,13 l-14,13 H{x1} z" fill="{NAVY}"/>')
            b.append(text(f"{x1 + 8:.1f}", y + 18, "per-OPD subscription", 13.5, "#fff", 600))
        else:
            b.append(f'<rect x="{x1 + 1:.1f}" y="{y}" width="{x2 - x1 - 2:.1f}" height="26" rx="4" fill="{RULES}"><title>{lab}: months {a}-{z}</title></rect>')
            b.append(text(f"{x1 + 8:.1f}", y + 15, f"{a}–{z} mo · {note}", 12, "#fff", 600))
    return svg(w, h, "".join(b), "Launch plan timeline",
               "Pilot months 0-3, Expand months 3-9, Integrate months 6-12, then Sustain with a per-OPD subscription.")


if __name__ == "__main__":
    for name, fn in [("journey", journey), ("orchestration", orchestration), ("ageing", ageing),
                     ("waits", waits), ("fallbacks", fallbacks), ("timeline", timeline)]:
        (OUT / f"{name}.svg").write_text(fn())
        print("wrote", name)
