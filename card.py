"""CARD: आपका 1080x1350 design। रंग, logo, label और design यहीं बदलो।"""
import html
import os
import tempfile
from pathlib import Path
from string import Template

PAGE_NAME = "प्रवाह टाइम्स"
LOGO_URL = "https://pravahtimes.com/wp-content/uploads/2026/07/cropped-WhatsApp-Image-2026-07-02-at-4.54.55-PM.jpeg"
ACCENT = "#FFC928"
BACKGROUND = "#070B18"
AI_LABEL = "सांकेतिक AI तस्वीर"
ROOT = Path(__file__).resolve().parent

TEMPLATE = r'''<!DOCTYPE html>
<html lang="hi"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Mukta:wght@600;800&display=block">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;overflow:hidden;font-family:Mukta,sans-serif;color:#fff;background:$bg}
.photo{position:absolute;inset:0;width:1080px;height:1350px;object-fit:cover;object-position:center top}
.shade{position:absolute;left:0;right:0;bottom:0;height:780px;background:linear-gradient(to bottom,rgba(7,11,24,0) 0%,rgba(7,11,24,.88) 42%,$bg 100%)}
.frame{position:absolute;inset:24px;border:3px solid $accent}
.logo{position:absolute;top:56px;right:56px;width:180px;height:180px;border-radius:50%;background:#fff;color:$bg;border:8px solid $accent;display:flex;align-items:center;justify-content:center;text-align:center;font-size:40px;line-height:1.1;font-weight:800;overflow:hidden;box-shadow:0 12px 32px rgba(0,0,0,.5)}
.logo img{width:100%;height:100%;object-fit:contain}
.ai{position:absolute;top:56px;left:56px;font-size:24px;font-weight:600;padding:2px 16px;border-radius:30px;background:rgba(7,11,24,.6)}
.bottom{position:absolute;left:72px;right:72px;bottom:88px;display:flex;flex-direction:column;align-items:center;gap:36px;text-align:center}
.rule{display:flex;align-items:center;gap:16px}
.rule i{display:block;width:180px;height:4px;background:$accent}
.rule b{width:22px;height:22px;background:$accent;transform:rotate(45deg)}
h1{font-size:92px;line-height:1.35;font-weight:800;text-shadow:0 6px 24px rgba(0,0,0,.9);width:100%}
h1 div{text-wrap:balance}
h1 span{background:$accent;color:$bg;padding:0 28px;text-shadow:none;box-decoration-break:clone;-webkit-box-decoration-break:clone}
</style></head><body>
<img class="photo" src="$photo">
<div class="shade"></div><div class="frame"></div>
<div class="logo">$logo</div>
<div class="ai">$ai_label</div>
<div class="bottom">
  <div class="rule"><i></i><b></b><i></i></div>
  <h1><div>$pre</div><div><span>$highlight</span></div><div>$post</div></h1>
</div>
<script>
window.addEventListener('load',async()=>{
  const sample='हिंदी समाचार';
  const f=await document.fonts.load('800 90px Mukta',sample);
  await document.fonts.load('600 24px Mukta',sample);
  await document.fonts.ready;
  if(!f.length){document.body.dataset.ready='nofont';return}
  const h=document.querySelector('h1');
  h.querySelectorAll('div').forEach(d=>{if(!d.textContent.trim())d.remove()});
  let size=92;
  while(size>48 && (h.offsetHeight>470 || h.scrollWidth>h.clientWidth)){size-=2;h.style.fontSize=size+'px'}
  document.body.dataset.ready='1';
});
</script>
</body></html>
'''


def find_logo():
    """logo.png या logo.jpg; न हो तो website से एक बार download।"""
    for name in ("logo.png", "logo.jpg"):
        if (ROOT / name).exists():
            return ROOT / name
    try:
        import requests
        r = requests.get(LOGO_URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        if r.content[:3] == b"\xff\xd8\xff" or r.content[:4] == b"\x89PNG":
            path = ROOT / "logo.jpg"
            path.write_bytes(r.content)
            return path
        print("Logo link से image नहीं मिली")
    except Exception as e:
        print("Logo download नहीं हुआ:", type(e).__name__)
    return None


def build_html(photo, head):
    logo = find_logo()
    return Template(TEMPLATE).substitute(
        photo=Path(photo).resolve().as_uri(),
        logo=f'<img src="{logo.as_uri()}">' if logo else html.escape(PAGE_NAME),
        ai_label=html.escape(AI_LABEL), accent=ACCENT, bg=BACKGROUND,
        **{k: html.escape(v) for k, v in head.items()})


def render(photo, head, out):
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp:
        page_file = Path(tmp) / "card.html"
        page_file.write_text(build_html(photo, head), encoding="utf-8")
        with sync_playwright() as p:
            exe = os.getenv("CHROMIUM_PATH")
            browser = p.chromium.launch(**({"executable_path": exe} if exe else {}))
            page = browser.new_page(viewport={"width": 1080, "height": 1350})
            page.goto(page_file.as_uri())
            page.wait_for_selector("body[data-ready]", timeout=60000)
            if page.get_attribute("body", "data-ready") != "1":
                raise RuntimeError("Hindi font load नहीं हुआ; अगले run में फिर कोशिश होगी")
            page.screenshot(path=str(out), type="jpeg", quality=92)
            browser.close()
    return out
