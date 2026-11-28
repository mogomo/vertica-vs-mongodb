"""Build the narration Word file and narration.md from script_content.py.

    python build_docx.py ../Vertica_vs_MongoDB_Narration.docx      # needs python-docx

The same look as the vfts film's narration file: US Letter, 1 inch margins, Calibri, a dark title,
"Scene N. Title" headings, one grey italic line for the editor (recording, length, what is on screen),
the spoken text as plain 12 pt paragraphs, a line after each scene. It also writes ../narration.md,
which manim/film.py reads (one "## NN - Title" per scene).
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import script_content as C  # noqa: E402

OUT = Path(sys.argv[1])
MD = HERE.parent / "narration.md"
FONT = "Calibri"
DARK = RGBColor(0x1F, 0x1E, 0x1B)
GREY = RGBColor(0x5F, 0x5E, 0x5A)
RULE = "C9C8C4"
SAY = "Say V-F-T-S as four letters and UDx as \"U-D-X\". Numbers as written in the text."


def words(text):
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.%-]*", text))


mmss = lambda x: f"{int(x // 60)}:{int(round(x % 60)):02d}"
n_words = [sum(words(p) for p in s[4]) for s in C.SCENES]
secs = [n / C.WPM * 60 for n in n_words]
speech = sum(secs)
film = (C.OPEN_MARK + C.COLD_OPEN + speech + C.GAP * (len(C.SCENES) - 1) + C.HOLD_END + C.CLOSE_MARK
        + C.DISCLAIMER_CARD)
assert film < C.MAX_SECONDS, f"film runs {mmss(film)}, over {mmss(C.MAX_SECONDS)}"
for s in C.SCENES:
    text = " ".join(s[4])
    assert "[" not in text and "—" not in text and "(" not in text, s[0]
    assert not re.search(r"@|\b\d+\.\d+\.\d+\.\d+\b", text), s[0]

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
doc.core_properties.title = C.TITLE
doc.core_properties.subject = "Video narration script"
doc.core_properties.author = ""


def para(text="", size=12, color=None, bold=False, italic=False, before=0, after=8, line=None, keep=False):
    p = doc.add_paragraph()
    if text:
        r = p.add_run(text)
        r.font.name, r.font.size, r.bold, r.italic = FONT, Pt(size), bold, italic
        if color is not None:
            r.font.color.rgb = color
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if line:
        pf.line_spacing = line
    if keep:
        pf.keep_with_next = True
    return p


def rule_below(p):
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "6"), ("space", "6"), ("color", RULE)):
        b.set(qn(f"w:{k}"), v)
    bdr.append(b)
    pPr.append(bdr)


def heading(text, before=18):
    return para(text, size=14, color=DARK, bold=True, before=before, after=4, keep=True)


def editor_line(text):
    return para(text, size=9.5, color=GREY, italic=True, after=7, keep=True)


# footer: page number
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run()
r.font.size, r.font.color.rgb = Pt(9), RGBColor(0x88, 0x87, 0x80)
for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if tag:
        f = OxmlElement("w:fldChar")
        f.set(qn("w:fldCharType"), tag)
        r._r.append(f)
    else:
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = txt
        r._r.append(it)

# title block
para(C.TITLE, size=20, color=DARK, bold=True, after=8)
para("Video narration script. One block per scene: the heading and the grey line are for the editor; the "
     "paragraphs below them are the spoken text, ready to copy. Record one MP3 file per scene, named as "
     "shown. " + SAY, size=11, color=GREY, after=12)
para(C.RECORD_NOTE, size=11, color=DARK, bold=True, after=12)
p = para(f"{C.VERSION}. {len(C.SCENES)} scenes, {sum(n_words):,} spoken words (about {mmss(speech)} at "
         f"{C.WPM} words per minute); the whole film about {mmss(film)} with the logos, the cold open, the "
         f"pauses between scenes and the closing card.", size=10, color=GREY, after=10)
rule_below(p)

heading("Visual rules", before=12)
for rule in C.VISUAL_RULES:
    p = para("•  " + rule, size=10, color=GREY, after=3)
rule_below(p)

heading("Opening. Rocket Software mark and cold open", before=12)
p = editor_line(C.OPENING)
rule_below(p)

for (num, title, mp3, screen, paras), nw, sec_len in zip(C.SCENES, n_words, secs):
    heading(f"Scene {num}. {title}")
    editor_line(f"Recording: {mp3}. Length {mmss(sec_len)} ({nw} words). On screen: {screen}.")
    for t in paras:
        p = para(t, size=12, after=8, line=1.33)
    rule_below(p)

heading("Closing. Rocket Software mark and disclaimer")
editor_line(C.CLOSING)
para(C.DISCLAIMER, size=12, after=8, line=1.33)

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)

# narration.md for manim/film.py (and for reading on GitHub)
md = [f"# {C.TITLE}", "",
      f"{C.VERSION}. Generated from `narration_src/script_content.py` by `narration_src/build_docx.py`; "
      f"edit the words there. One recording per scene (`AUDIO/voice_NN.mp3`). {SAY}", "",
      f"{len(C.SCENES)} scenes, {sum(n_words):,} words, about {mmss(speech)} of speech, the film about {mmss(film)}.", "",
      "**Opening (not spoken):** " + C.OPENING, "", "---", ""]
for num, title, mp3, screen, paras in C.SCENES:
    md += [f"## {int(num):02d} - {title}", "", f"**On screen:** {screen}.", ""]
    for t in paras:
        md += [t, ""]
md += ["---", "", "**Closing (not spoken):** " + C.CLOSING, "", "**Disclaimer card (silent):** " + C.DISCLAIMER, ""]
MD.write_text("\n".join(md), encoding="utf-8")

print(OUT)
print(MD)
print(f"{sum(n_words)} words, speech {mmss(speech)}, film about {mmss(film)} at {C.WPM} wpm")
for (num, title, *_), nw, sl in zip(C.SCENES, n_words, secs):
    print(f"  {num:>2} {mmss(sl)} {nw:4d} w  {title}")
