# -*- coding: utf-8 -*-
"""Regenerate the AIV-TestProject PDF fixtures (spec of the originals):

  sample-10p-text.pdf   10 pages x 12 lines, selectable text
  sample-100p-text.pdf  100 pages, same pattern
  sample-100p-scan.pdf  100 pages, image-only (noise JPEG, ~18 MB total)
  tab-1.pdf..tab-5.pdf  2 pages each, small text
  sample-jbig2.pdf / sample-jpx.pdf / sample-cjk-cmap.pdf  one page each,
      hand-assembled; each needs a file the PDF engine fetches from outside
      the document (spec-029: a viewer without them paints blank pages)

Line pattern is load-bearing: e2e scripts assert on
"Page {p} line {l}: The quick brown fox jumps over the lazy dog. ..."
and the PDF suite searches "Page 8". Keep it if you ever edit this.

Usage (pywork python):
  python make-fixtures.py [--target DIR] [--force]
Defaults to %USERPROFILE%\\Desktop\\AIV-TestProject\\pdf; refuses to
overwrite existing fixtures unless --force.
"""
import argparse
import io
import os
import random

LINE = ("Page {p} line {l}: The quick brown fox jumps over the lazy dog. "
        "Pack my box with five dozen liquor jugs.")
LINES_PER_PAGE = 12


def pdf_libs():
    """reportlab, imported where it is used — the module must stay importable
    without it. handoff_fixtures() and the spec-020 literals below are needed
    on machines where the PDF library is missing (pywork had none from at
    least 2026-11-08 to 2026-12-17); a top-level import used to fail the
    WHOLE script at load (0.8.39 round: the shortcut fixtures had to be built
    through a stub). Only the PDF jobs require the library; they call this
    first, before anything is written or deleted."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError as e:
        raise SystemExit(
            "this interpreter has no reportlab — the PDF fixtures need it "
            "(python -m pip install reportlab): %s" % e)
    return A4, canvas


def text_pdf(path, pages, header=None):
    A4, canvas = pdf_libs()
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    for p in range(1, pages + 1):
        if header:
            c.setFont("Helvetica-Bold", 14)
            c.drawString(72, h - 60, header)
        c.setFont("Helvetica", 11)
        for l in range(1, LINES_PER_PAGE + 1):
            c.drawString(72, h - 90 - (l - 1) * 22, LINE.format(p=p, l=l))
        c.showPage()
    c.save()


def scan_pdf(path, pages, seed=42):
    # Tuned to land near the original 18.4 MB spec (pure pixel noise is
    # incompressible; 2px blocks + q40 at 150dpi-ish hits the range).
    from PIL import Image
    from reportlab.lib.utils import ImageReader
    A4, canvas = pdf_libs()
    rng = random.Random(seed)
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    W, H, B = 880, 1240, 2
    for _ in range(pages):
        img = Image.new("RGB", (W, H))
        px = img.load()
        for by in range(0, H, B):
            base = rng.randrange(220, 256)
            for bx in range(0, W, B):
                v = max(0, min(255, base + rng.randrange(-14, 15)))
                for dy in range(B):
                    for dx in range(B):
                        px[bx + dx, by + dy] = (v, v, v)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=40)
        buf.seek(0)
        c.drawImage(ImageReader(buf), 0, 0, width=w, height=h)
        c.showPage()
    c.save()


# --- spec-029 (0.8.46): engine-external-file fixtures -----------------------
# Three one-page PDFs assembled byte by byte (no paper content). Each one
# needs a file the PDF engine fetches from OUTSIDE the document — a decoder
# component or a character table — so a viewer that does not ship those
# files paints a blank page (owner 2026-12-21: a scanned paper that was all
# white however far he scrolled). Line pattern etc. above stay untouched.

def _u32(v):
    return bytes([(v >> 24) & 255, (v >> 16) & 255, (v >> 8) & 255, v & 255])


def _jbig2_segment(number, seg_type, body):
    """ITU-T T.88 segment header: number, flags (type in the low 6 bits), no
    referred-to segments, 1-byte page association, known data length."""
    return _u32(number) + bytes([seg_type, 0x00, 0x01]) + _u32(len(body)) + body


def _jbig2_page_info(w, h):
    """T.88 7.3. An embedded JBIG2 stream must open with one of these; the
    engine's decoder rejects the stream without it (Jbig2Error)."""
    return _jbig2_segment(0, 48, _u32(w) + _u32(h) + _u32(0) + _u32(0)
                          + bytes(3) + bytes(38 - 19))


def _jbig2_generic_region(w, h, data):
    """T.88 7.4.1 immediate lossless generic region, template 0, arithmetic
    coded. All-zero arithmetic bytes decode through the engine's real WASM
    decoder to a fixed pattern, about 64 % dark (20 913 of 32 768 px)."""
    at_pixels = bytes([3, 0xFF, 0xFD, 0xFF, 2, 0xFE, 0xFE, 0xFE])
    return _jbig2_segment(1, 38, _u32(w) + _u32(h) + _u32(0) + _u32(0)
                          + bytes([0x00, 0x00]) + at_pixels + data)


def _stream_obj(dict_extra, data):
    return b"<< /Length %d %s>>\nstream\n" % (len(data), dict_extra) + data + b"\nendstream"


def _assemble_pdf(path, objs):
    """Write `objs` (complete object bodies) as one classic-xref PDF."""
    out = [b"%PDF-1.4\n"]
    offsets = []
    pos = len(out[0])
    for i, body in enumerate(objs):
        offsets.append(pos)
        piece = b"%d 0 obj\n" % (i + 1) + body + b"\nendobj\n"
        out.append(piece)
        pos += len(piece)
    xref = pos
    x = "xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    x += "".join("%010d 00000 n \n" % o for o in offsets)
    x += "trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objs) + 1, xref)
    out.append(x.encode("ascii"))
    with open(path, "wb") as f:
        f.write(b"".join(out))


_ONE_PAGE_HEAD = [
    b"<< /Type /Catalog /Pages 2 0 R >>",
    b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
]


def _image_page_pdf(path, img, w, h, image_dict):
    """One 300x200 page holding a single full-size image XObject."""
    _assemble_pdf(path, _ONE_PAGE_HEAD + [
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R "
        b"/Resources << /XObject << /Im0 5 0 R >> >> >>",
        _stream_obj(b"", b"q %d 0 0 %d 20 20 cm /Im0 Do Q" % (w, h)),
        _stream_obj(b"/Type /XObject /Subtype /Image /Width %d /Height %d " % (w, h)
                    + image_dict, img),
    ])


def jbig2_pdf(path):
    """sample-jbig2.pdf: the picture is a JBIG2 stream — the encoding of the
    owner's scanned paper; the engine decodes it with an external component."""
    img = _jbig2_page_info(256, 128) + _jbig2_generic_region(256, 128, bytes(16384))
    _image_page_pdf(path, img, 256, 128,
                    b"/ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /JBIG2Decode")


def jpx_pdf(path):
    """sample-jpx.pdf: the picture is a JPEG2000 codestream — the other half
    of the same decoder component (8 px light/dark stripes, half dark)."""
    from PIL import Image
    img = Image.new("L", (256, 128), 255)
    px = img.load()
    for y in range(128):
        for x in range(0, 256, 16):
            for dx in range(8):
                px[x + dx, y] = 0
    buf = io.BytesIO()
    img.save(buf, format="JPEG2000")
    _image_page_pdf(path, buf.getvalue(), 256, 128,
                    b"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /JPXDecode")


CJK_SAMPLE = "中文测试样本"


def cjk_cmap_pdf(path):
    """sample-cjk-cmap.pdf: text in a CID font whose character table is NOT
    in the file (/UniGB-UCS2-H, no embedded font program) — the engine must
    fetch the table from outside or the characters are lost."""
    content = ("BT /F1 28 Tf 24 110 Td <%s> Tj ET"
               % CJK_SAMPLE.encode("utf-16-be").hex().upper()).encode("ascii")
    _assemble_pdf(path, _ONE_PAGE_HEAD + [
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        _stream_obj(b"", content),
        b"<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light "
        b"/Encoding /UniGB-UCS2-H /DescendantFonts [6 0 R] >>",
        b"<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light "
        b"/CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 5 >> "
        b"/FontDescriptor 7 0 R /DW 1000 >>",
        b"<< /Type /FontDescriptor /FontName /STSong-Light /Flags 4 "
        b"/FontBBox [-25 -254 1000 880] /ItalicAngle 0 /Ascent 880 /Descent -254 "
        b"/CapHeight 880 /StemV 93 >>",
    ])


# The engine-external trio, in the order the PDF suite opens them.
ENGINE_JOBS = [
    ("sample-jbig2.pdf", jbig2_pdf),
    ("sample-jpx.pdf", jpx_pdf),
    ("sample-cjk-cmap.pdf", cjk_cmap_pdf),
]


DEMO_EXE_SRC = """// demo.exe fixture — a REAL tiny console program so the owner's
// right-click "Run" verification actually runs something (0.6.11: the old
// fixture was a fake PE header and the OS rightly refused to launch it).
fn main() {
    println!("Hello from demo.exe - AI Project Viewer run test.");
    println!("This window stays open until you press Enter.");
    let mut line = String::new();
    std::io::stdin().read_line(&mut line).ok();
}
"""


LNK_TARGET_VBS = """' demo-lnk-target.vbs -- what demo.lnk launches (spec-027).
' Writes ONE marker file and exits, in wscript //B batch mode: windowless,
' so a guard that launches it BY MISTAKE stays invisible on the owner's
' desktop (zero-disturbance red line) yet is detectable (the marker).
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
fso.CreateTextFile(here & "\\demo-lnk-launched.marker", True).Write "launched"
"""


def make_shortcut(lnk_path, target, args="", workdir=None):
    """Create a Windows .lnk through the shell's own COM shortcut API
    (WScript.Shell) — the object Explorer's "New Shortcut" writes. ASCII-only
    command text; a non-ASCII PATH rides CreateProcessW as UTF-16, which is
    fine (the GBK pitfall in architecture.md §0 is about BOM-less .ps1 FILES)."""
    import subprocess
    q = lambda s: str(s).replace("'", "''")
    ps = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
          "$s.TargetPath = '%s'; $s.Arguments = '%s'; $s.WorkingDirectory = '%s';"
          "$s.Save()" % (q(lnk_path), q(target), q(args),
                         q(workdir or os.path.dirname(target))))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                   check=True, capture_output=True)


def handoff_fixtures(project_root):
    """spec-006 menu fixtures — created only when absent (static, tiny):
    example.url (http(s) InternetShortcut) and demo.exe (a real, tiny
    rustc-compiled console app: prints two lines, waits for Enter).
    spec-027 (0.8.39) adds demo.lnk -> wscript //B demo-lnk-target.vbs: a
    REAL shortcut for the tree-click / Run guards. Its target is windowless
    and only drops a marker file, so the suites never show anything even if
    a guard's launch gate were broken (they dry-run: AIV_TEST_PROJECT)."""
    url = os.path.join(project_root, "example.url")
    if not os.path.exists(url):
        with open(url, "w", encoding="ascii", newline="\r\n") as f:
            f.write("[InternetShortcut]\r\n"
                    "URL=https://example.com/aiv-handoff\r\n"
                    "IconIndex=1\r\n")
    exe = os.path.join(project_root, "demo.exe")
    if not os.path.exists(exe):
        import shutil
        import subprocess
        import tempfile
        rustc = shutil.which("rustc") or os.path.expandvars(
            r"%USERPROFILE%\.cargo\bin\rustc.exe")
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "demo_exe.rs")
            with open(src, "w", encoding="utf-8") as f:
                f.write(DEMO_EXE_SRC)
            subprocess.run([rustc, "-O", "-o", exe, src], check=True)
    vbs = os.path.join(project_root, "demo-lnk-target.vbs")
    if not os.path.exists(vbs):
        with open(vbs, "w", encoding="ascii", newline="\r\n") as f:
            f.write(LNK_TARGET_VBS)
    lnk = os.path.join(project_root, "demo.lnk")
    if not os.path.exists(lnk):
        wscript = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                               "System32", "wscript.exe")
        make_shortcut(lnk, wscript, '//B "%s"' % vbs, project_root)


def spine_pdf(path):
    """arXiv-style page: rotated left-spine text + dense text above and
    below a sparse author band (0.8.9 select-everything trap: the spine's
    tall bbox gave it a page-scale row-merge radius, and the whitespace
    band had no real rows to clamp onto)."""
    A4, canvas = pdf_libs()
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    c.saveState()
    c.translate(30, h - 50)
    c.rotate(-90)
    c.setFont("Helvetica", 10)
    c.drawString(0, 0, "arXiv:0000.0000v1 [q-fin.CP] 1 Jan 2026 SPINE TRAP")
    c.restoreState()
    c.setFont("Helvetica", 11)
    for i in range(1, 9):
        c.drawString(70, h - 70 - 18 * i,
                     f"Top line {i}: the quick brown fox jumps over the lazy dog.")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(70, h - 280, "Author Band Whitespace")
    c.setFont("Helvetica", 10)
    c.drawString(70, h - 305, "Somewhere University")
    for i in range(1, 9):
        c.drawString(70, h - 380 - 18 * i,
                     f"Bottom line {i}: pack my box with five dozen liquor jugs.")
    c.showPage()
    c.save()


def _w(root, rel, text, encoding="utf-8", bom=False):
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        if bom:
            f.write(b"\xef\xbb\xbf")
        if isinstance(text, bytes):
            f.write(text)
        else:
            f.write(text.encode(encoding))


# spec-020 fixtures. Plain-literal module constants on purpose: they were
# once materialized by ast-extracting these literals on a machine without
# reportlab. Since 2026-12-17 the module imports without the library
# (pdf_libs is lazy), so importlib is enough — the literals stay plain
# strings all the same.
# phase3 asserts: >=4 .katex-display, inline .katex present, 3 rendered
# diagrams, currency/escaped dollars literal, python fence still colored.
MATH_MERMAID_DEMO = r"""# Math & Diagrams Demo (spec-020)

This file exercises the two rendering capabilities added in 0.8.24:
LaTeX math (inline and display) and Mermaid diagrams.

## Inline math

The mass–energy relation $E = mc^2$ renders inside the sentence, and so do
Greek letters like $\alpha + \beta \geq \gamma$ and a fraction $\frac{1}{2}$.

## Display math

$$
\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}
$$

A matrix and its determinant:

$$
A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}, \qquad \det(A) = 1 \cdot 4 - 2 \cdot 3 = -2
$$

Aligned multi-line equations:

$$
\begin{aligned}
\nabla \cdot \mathbf{E} &= \frac{\rho}{\varepsilon_0} \\
\nabla \cdot \mathbf{B} &= 0
\end{aligned}
$$

A `math` fence works too:

```math
\sum_{n=1}^{\infty} \frac{1}{n^2} = \frac{\pi^2}{6}
```

## Dollars that are NOT math

The license costs \$100 (escaped dollar), and prices like $50 and $70
written with spaces stay plain currency, never formulas.

## Mermaid diagrams

### Flowchart

```mermaid
flowchart TD
    Start([Open a Markdown file]) --> Check{Has math or diagrams?}
    Check -- math --> Katex[KaTeX typesets formulas]
    Check -- diagrams --> Lazy[Load Mermaid on demand]
    Check -- neither --> Plain[Plain rendering]
    Katex --> Done([Shown])
    Lazy --> Done
    Plain --> Done
```

### Sequence

```mermaid
sequenceDiagram
    actor U as User
    participant V as AI Project Viewer
    participant M as Mermaid engine
    U->>V: Open a document with a diagram
    V->>M: First diagram triggers the load
    M-->>V: SVG
    V-->>U: Diagram on screen
```

### Gantt (CJK labels)

```mermaid
gantt
    title 发版计划
    dateFormat YYYY-MM-DD
    section 渲染
    数学公式 :done, 2026-11-08, 1d
    流程图 :active, 2026-11-08, 1d
    section 验证
    样例与截图 :2026-11-09, 1d
```

## Normal code fences are untouched

```python
def area(r: float) -> float:
    return 3.14159 * r * r
```
"""

# One valid + one broken diagram: a syntax error must stay local (flagged
# block, source kept) and never take the neighbouring diagram down.
MERMAID_BROKEN = r"""# Mermaid error path (spec-020)

```mermaid
flowchart LR
    Good --> Diagram
```

```mermaid
flowchart LR
    this is --> --> not ((( valid
```
"""


def rebuild_project(root):
    """Recreate the FULL AIV-TestProject fixture IN-REPO (owner 2026-10-24:
    deleted the Desktop copy — "别放桌面,仓库里找个地方放"). Content is
    pinned to what the e2e suites assert (phase3/pdf-suite/git-suite…),
    not a byte-for-byte clone of the lost original. Tree stays NON-git
    (git-suite's third instance)."""
    import shutil as _sh

    pdf_libs()  # fail HERE, while the old tree is still intact
    _sh.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "data"))
    os.makedirs(os.path.join(root, "assets"))

    _w(root, "README.md", "\n".join([
        "# AI Project Viewer Fixture",
        "",
        "Sample markdown with a [link](https://example.com/aiv) and prose "
        "for the paper-typography guards.",
        "",
        "## Tasks",
        "",
        "- [x] fixture lives in the repo now",
        "- [ ] keep the desktop clean",
        "",
        "## Code",
        "",
        "```python",
        "def main() -> None:",
        "    print('fixture')",
        "```",
        "",
    ]) + "\n")
    _w(root, "config.yaml", "name: aiv-fixture\nversion: 2\n")
    _w(root, "notes.txt", "fixture notes\nsecond line\n")
    _w(root, "sample.csv", "id,name,score\n1,alpha,10\n2,beta,20\n")
    _w(root, "server.log",
       "2026-10-24 10:00:00 INFO boot ok\n2026-10-24 10:00:01 WARN warm\n")
    _w(root, "metrics.json",
       '{"project": "aiv", "files": 31, "ok": true}\n')
    _w(root, "main.py", '# Entry point\nprint("AIV fixture")\n')
    _w(root, "utils.py", "def add(a, b):\n    return a + b\n")
    # Lives under src/ like the original fixture: phase3's identity guard
    # asserts data-rel ENDS WITH "/index.html" (a slash-carrying rel).
    _w(root, "src/index.html",
       "<!doctype html>\n<h1>HTML viewed as Code</h1>\n<p>fixture</p>\n")
    _w(root, "hello.bat", "@echo off\necho fixture\n")
    _w(root, "hello.ps1", "Write-Host fixture\n")
    _w(root, "sample.msi", b"MSI fixture stub " + b"\0" * 512)
    _w(root, "demo.mp4",
       b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
       + b"\x00\x00\x00\x08free")
    # NOTE: tree_row("main.py") matches this row first when src/ is
    # expanded (src's children precede root files in DOM) — it must carry
    # the "Entry point" string phase3 asserts.
    _w(root, "src/main.py", '# Entry point (src copy)\nfrom utils import add\n')
    # spec-018 link-jump guards: one doc in a subfolder whose links cover
    # every dirty href form (../, %20, #fragment) + the spaced target it
    # names (written separately so the space survives any tooling).
    _w(root, "docs/guide.md", "\n".join([
        "# Link Guide (spec-018 fixture)",
        "",
        "Links in every dirty form the resolver must canonicalize:",
        "",
        "- [deep main](../src/main.py) — up-and-out of docs/",
        "- [spaced](my%20file.md) — percent-encoded space",
        "- [anchored](../README.md#tasks) — fragment must strip",
        "",
    ]) + "\n")
    _w(root, "docs/my file.md",
       "# My File\n\nA name with a space, reached through a `%20` href.\n")
    # spec-020 math + mermaid demo (owner 2026-11-08 "写一个带数学公式和
    # 画图的md样例"); content is the MATH_MERMAID_DEMO constant below.
    _w(root, "docs/math-mermaid-demo.md", MATH_MERMAID_DEMO)
    _w(root, "edge-cases/mermaid-broken.md", MERMAID_BROKEN)
    _w(root, "src/deep/migrations/001_init.sql",
       "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);\n")

    # edge-cases: encodings + size guards (manifest per testing.md §1.5)
    _w(root, "edge-cases/chinese-gb18030.txt",
       "编码兜底正确:GB18030 fixture\n", encoding="gb18030")
    _w(root, "edge-cases/utf8-bom.txt", "BOM fixture\n", bom=True)
    _w(root, "edge-cases/utf16.txt", "UTF-16 fixture\n", encoding="utf-16")
    _w(root, "edge-cases/binary-blob.bin",
       bytes(range(256)) * 16)
    _w(root, "edge-cases/large-5mb.txt",
       "".join(f"line {i:07d} filler text for size guard\n"
               for i in range(60000)))
    with open(os.path.join(root, "edge-cases", "huge-21mb.bin"), "wb") as f:
        chunk = bytes(range(256)) * 4096
        for _ in range(21):
            f.write(chunk)

    # assets: five image formats; the SVG deliberately carries script
    # payloads (rendered as <img> they must never execute — acceptance §1.5)
    from PIL import Image
    img = Image.new("RGB", (480, 320))
    px = img.load()
    for y in range(320):
        for x in range(480):
            px[x, y] = (x * 255 // 480, y * 255 // 320, 128)
    img.save(os.path.join(root, "assets", "photo.jpg"), quality=85)
    img.save(os.path.join(root, "assets", "picture.png"))
    img.save(os.path.join(root, "assets", "banner.webp"))
    pal = Image.new("P", (16, 16))
    pal.putpalette([i // 3 % 256 for i in range(768)])
    pal.save(os.path.join(root, "assets", "icon.gif"))
    _w(root, "assets/logo.svg",
       '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="40" '
       'onload="window.__svgOnloadRan=1">'
       "<script>alert(1)</script>"
       '<rect width="120" height="40" fill="#3b8efb"/>'
       '<text x="8" y="26" font-size="14" fill="#fff">AIV</text></svg>\n')

    handoff_fixtures(root)

    # pdf/ via the same jobs as main()
    pdf_dir = os.path.join(root, "pdf")
    os.makedirs(pdf_dir, exist_ok=True)
    text_pdf(os.path.join(pdf_dir, "sample-10p-text.pdf"), 10)
    text_pdf(os.path.join(pdf_dir, "sample-100p-text.pdf"), 100)
    for i in range(1, 6):
        text_pdf(os.path.join(pdf_dir, f"tab-{i}.pdf"), 2,
                 header=f"Tab fixture {i}")
    spine_pdf(os.path.join(pdf_dir, "sample-spine.pdf"))
    scan_pdf(os.path.join(pdf_dir, "sample-100p-scan.pdf"), 100)
    for name, job in ENGINE_JOBS:
        job(os.path.join(pdf_dir, name))
    print(f"project rebuilt at {root}")


FIXTURE_PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "fixtures", "AIV-TestProject")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target",
                    default=os.path.join(FIXTURE_PROJECT, "pdf"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--rebuild-project", action="store_true",
                    help="regenerate the FULL in-repo AIV-TestProject tree")
    args = ap.parse_args()
    os.makedirs(args.target, exist_ok=True)

    if args.rebuild_project:
        rebuild_project(FIXTURE_PROJECT)
        return

    handoff_fixtures(os.path.dirname(args.target.rstrip("\\/")))

    jobs = ([f"sample-{n}p-text.pdf" for n in (10, 100)]
            + [f"tab-{i}.pdf" for i in range(1, 6)]
            + ["sample-spine.pdf"] + [name for name, _ in ENGINE_JOBS])
    existing = [j for j in jobs + ["sample-100p-scan.pdf"]
                if os.path.exists(os.path.join(args.target, j))]
    if existing and not args.force:
        raise SystemExit(f"refusing to overwrite {existing}; pass --force")

    pdf_libs()
    text_pdf(os.path.join(args.target, "sample-10p-text.pdf"), 10)
    text_pdf(os.path.join(args.target, "sample-100p-text.pdf"), 100)
    spine_pdf(os.path.join(args.target, "sample-spine.pdf"))
    for i in range(1, 6):
        text_pdf(os.path.join(args.target, f"tab-{i}.pdf"), 2,
                 header=f"Tab fixture {i}")
    scan_pdf(os.path.join(args.target, "sample-100p-scan.pdf"), 100)
    for name, job in ENGINE_JOBS:
        job(os.path.join(args.target, name))

    from pypdf import PdfReader
    for f in sorted(os.listdir(args.target)):
        if f.endswith(".pdf"):
            path = os.path.join(args.target, f)
            print(f"{f}: {len(PdfReader(path).pages)} pages, "
                  f"{os.path.getsize(path) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
