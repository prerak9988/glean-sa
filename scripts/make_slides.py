"""
2-slide deck — Apple-style: big text, minimal words, room to breathe.
  Slide 1 — RAG Solution HLD
  Slide 2 — MCP Server: search() + chat() tools
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# ── Palette ───────────────────────────────────────────────────────────────────
DARK_BG    = RGBColor(0x0A, 0x0A, 0x0F)
CARD_BG    = RGBColor(0x16, 0x1E, 0x30)
BLUE       = RGBColor(0x1A, 0x73, 0xE8)
SOFT_BLUE  = RGBColor(0x64, 0xB5, 0xF6)
GREEN      = RGBColor(0x34, 0xA8, 0x53)
ORANGE     = RGBColor(0xFB, 0xBC, 0x04)
RED        = RGBColor(0xEA, 0x43, 0x35)
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
MUTED      = RGBColor(0x7A, 0x90, 0xB0)

prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

# ── Primitives ────────────────────────────────────────────────────────────────
def bg(slide, color=DARK_BG):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color

def rect(slide, x, y, w, h, color):
    s = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    return s

def txt(slide, text, x, y, w, h, size=14, bold=False,
        color=WHITE, align=PP_ALIGN.LEFT, wrap=True):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb

def hline(slide, x, y, w, color=MUTED, thick=1):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x+w), Inches(y))
    c.line.color.rgb = color
    c.line.width = Pt(thick)

def vline(slide, x, y, h, color=MUTED, thick=1):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x), Inches(y+h))
    c.line.color.rgb = color
    c.line.width = Pt(thick)

def arrow_h(slide, x, y, w, color=SOFT_BLUE):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x+w), Inches(y))
    c.line.color.rgb = color
    c.line.width = Pt(2)

def arrow_v(slide, x, y, h, color=SOFT_BLUE):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x), Inches(y+h))
    c.line.color.rgb = color
    c.line.width = Pt(2)

def pill(slide, x, y, w, h, label, color):
    rect(slide, x, y, w, h, color)
    txt(slide, label, x, y + (h-0.28)/2, w, 0.3,
        size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — RAG Solution HLD
# ══════════════════════════════════════════════════════════════════════════════
s1 = prs.slides.add_slide(blank)
bg(s1)

# Hero
txt(s1, "Advanced RAG Chatbot", 0.5, 0.22, 12.33, 1.0,
    size=42, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s1, "High-Level Architecture", 0.5, 1.1, 12.33, 0.45,
    size=19, color=MUTED, align=PP_ALIGN.CENTER)
hline(s1, 1.5, 1.6, 10.33, color=BLUE, thick=2)

# Column headers
txt(s1, "INGEST",       0.4,  1.72, 3.5,  0.32, size=11, bold=True, color=ORANGE,    align=PP_ALIGN.CENTER)
txt(s1, "RAG PIPELINE", 4.2,  1.72, 5.2,  0.32, size=11, bold=True, color=GREEN,     align=PP_ALIGN.CENTER)
txt(s1, "SURFACES",     9.7,  1.72, 3.33, 0.32, size=11, bold=True, color=SOFT_BLUE, align=PP_ALIGN.CENTER)
vline(s1, 4.05, 1.7, 5.5, color=MUTED)
vline(s1, 9.55, 1.7, 5.5, color=MUTED)

# ── Ingest: 4 stacked cards ───────────────────────────────────────────────────
ingest_data = [
    ("loader.py",   "Read docs · hash · detect type", ORANGE),
    ("manifest.py", "SQLite diff · skip unchanged",   ORANGE),
    ("pipeline.py", "Bootstrap groups · push · prune",ORANGE),
    ("Glean Index", "BM25 + Vectors + ACL",           BLUE),
]
iy = 2.12
for name, sub, col in ingest_data:
    rect(s1, 0.4, iy, 3.5, 1.0, CARD_BG)
    txt(s1, name, 0.58, iy+0.08, 3.2, 0.36, size=15, bold=True, color=col)
    txt(s1, sub,  0.58, iy+0.52, 3.2, 0.36, size=10, color=MUTED)
    if iy < 2.12 + 3*1.12:
        arrow_v(s1, 2.15, iy+1.0, 0.12, color=ORANGE)
    iy += 1.12

# ── RAG Pipeline: 8 phase pills 2×4 ──────────────────────────────────────────
phases = [
    ("① Guard",    RED),   ("② Route",   BLUE),
    ("③ Retrieve", GREEN), ("④ Rerank",  BLUE),
    ("⑤ Compress", BLUE),  ("⑥ Chat",    GREEN),
    ("⑦ Validate", ORANGE),("⑧ Return",  GREEN),
]
pw, ph, pg = 1.18, 0.58, 0.07
for i, (name, col) in enumerate(phases):
    row, ci = divmod(i, 4)
    px = 4.22 + ci*(pw+pg)
    py = 2.18 + row*0.85
    pill(s1, px, py, pw, ph, name, col)
    if ci < 3:
        arrow_h(s1, px+pw, py+ph/2, pg, color=MUTED)

txt(s1, "orchestrator.py  ·  user_email on every call  ·  trace_id on every response",
    4.2, 3.98, 5.2, 0.3, size=9, color=MUTED, align=PP_ALIGN.CENTER)

# obs strip
rect(s1, 4.2, 4.35, 5.2, 0.58, RGBColor(0x10, 0x1A, 0x2E))
txt(s1, "📓  tracing.py  —  span( ) wraps every phase  ·  dur_ms per call",
    4.3, 4.44, 5.0, 0.38, size=10, color=SOFT_BLUE, align=PP_ALIGN.CENTER)

# ── Surfaces: 3 stacked cards ─────────────────────────────────────────────────
surfaces_data = [
    ("FastAPI",     "/api/chat   /api/search", BLUE),
    ("Frontend",    "Dark-mode chat UI",       GREEN),
    ("MCP Server",  "search( )  +  chat( )",   ORANGE),
]
sy = 2.12
for name, sub, col in surfaces_data:
    rect(s1, 9.62, sy, 3.28, 1.0, CARD_BG)
    txt(s1, name, 9.78, sy+0.08, 3.0, 0.36, size=15, bold=True, color=col)
    txt(s1, sub,  9.78, sy+0.52, 3.0, 0.36, size=10, color=MUTED)
    sy += 1.12

# ── Key principles row ────────────────────────────────────────────────────────
hline(s1, 0.4, 5.52, 12.53, color=MUTED)
principles = [
    ("No vector DB",  "Glean is the retriever", BLUE),
    ("Rules router",  "0 ms · deterministic",   GREEN),
    ("ACL-safe gen",  "X-Glean-ActAs per call",  ORANGE),
    ("Grounded",      "Fallback on low score",   RED),
]
px = 0.4
for title, sub, col in principles:
    txt(s1, title, px, 5.62, 3.13, 0.42, size=16, bold=True, color=col)
    txt(s1, sub,   px, 6.06, 3.13, 0.3,  size=10, color=MUTED)
    px += 3.22


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — MCP Server: search() + chat()
# ══════════════════════════════════════════════════════════════════════════════
s2 = prs.slides.add_slide(blank)
bg(s2)

# Hero
txt(s2, "MCP Server", 0.5, 0.22, 12.33, 0.9,
    size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s2, "Two tools. One orchestrator. Zero duplication.", 0.5, 1.05, 12.33, 0.42,
    size=19, color=MUTED, align=PP_ALIGN.CENTER)
hline(s2, 1.5, 1.55, 10.33, color=ORANGE, thick=2)

# Centre divider
vline(s2, 6.66, 1.6, 5.7, color=MUTED)

# ── LEFT: search() ────────────────────────────────────────────────────────────
txt(s2, "search( )", 0.5, 1.68, 5.9, 0.72,
    size=34, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
txt(s2, "Fast retrieval  ·  No LLM", 0.5, 2.32, 5.9, 0.35,
    size=14, color=MUTED, align=PP_ALIGN.CENTER)

s_steps = [
    (RED,   "Guardrails", "Block injection & toxic input"),
    (BLUE,  "Retrieve",   "Glean Search  ·  X-Glean-ActAs"),
    (GREEN, "Return",     "title  ·  url  ·  snippet  ·  score"),
]
sy2 = 2.78
for col, title, sub in s_steps:
    rect(s2, 0.5, sy2, 5.9, 1.0, CARD_BG)
    txt(s2, title, 0.72, sy2+0.08, 5.5, 0.38, size=18, bold=True, color=col)
    txt(s2, sub,   0.72, sy2+0.55, 5.5, 0.35, size=11, color=MUTED)
    if sy2 < 2.78 + 2*1.15:
        arrow_v(s2, 3.45, sy2+1.0, 0.15, color=GREEN)
    sy2 += 1.15

rect(s2, 0.5, 6.28, 5.9, 0.55, RGBColor(0x0A, 0x22, 0x14))
txt(s2, "Use when the agent needs sources, not a generated answer",
    0.65, 6.37, 5.6, 0.38, size=11, color=GREEN)

# ── RIGHT: chat() ─────────────────────────────────────────────────────────────
txt(s2, "chat( )", 6.95, 1.68, 5.9, 0.72,
    size=34, bold=True, color=ORANGE, align=PP_ALIGN.CENTER)
txt(s2, "Full 8-phase RAG  ·  Grounded answer", 6.95, 2.32, 5.9, 0.35,
    size=14, color=MUTED, align=PP_ALIGN.CENTER)

c_steps = [
    (RED,    "Guardrails",      "Block toxic / injection input"),
    (BLUE,   "Route",           "GLEAN · WEB · API · HYBRID"),
    (GREEN,  "Retrieve",        "Glean Search or DuckDuckGo"),
    (BLUE,   "Rerank + Compress","Cross-encoder  ·  dedup  ·  trim"),
    (ORANGE, "Glean Chat API",  "SYSTEM_INSTRUCTION  ·  ACL-safe"),
    (RED,    "Validate",        "Score ≥ 0.5  or  'I don't know'"),
]
cy2 = 2.78
for col, title, sub in c_steps:
    h = 0.72
    rect(s2, 6.95, cy2, 5.9, h, CARD_BG)
    txt(s2, title, 7.15, cy2+0.04, 5.5, 0.34, size=14, bold=True, color=col)
    txt(s2, sub,   7.15, cy2+0.40, 5.5, 0.28, size=10, color=MUTED)
    if cy2 < 2.78 + 5*0.78:
        arrow_v(s2, 9.9, cy2+h, 0.06, color=ORANGE)
    cy2 += h + 0.06

txt(s2, "Both tools call the same orchestrator.py  —  one security fix protects both",
    0.5, 7.22, 12.33, 0.28, size=10, color=MUTED, align=PP_ALIGN.CENTER)

# Save
prs.save("glean_sa_slides.pptx")
print("Saved → glean_sa_slides.pptx")
