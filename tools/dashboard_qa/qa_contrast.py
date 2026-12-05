"""Auditoria de contraste POR PIXEL (ver LEIA-ME.md). Uso: python qa_contrast.py dashboard.html"""

import io
import os
import re
import sys

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

URL = "file://" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/preview_eda.html")
COLLECT = """([rootSel, full]) => {
  const out=[]; const sx=full?window.scrollX:0, sy=full?window.scrollY:0;
  const root=document.querySelector(rootSel);
  const box=root.tagName==='DIALOG'?root.querySelector('.dlg'):null; const clip=box?box.getBoundingClientRect():null;
  const walker=document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT); let el;
  while(el=walker.nextNode()){
    const tag=el.tagName.toLowerCase(); if(['script','style','template','noscript'].includes(tag)) continue;
    if(el.closest('template,noscript')) continue;
    const d=el.closest('details'); if(d && !d.open && !el.closest('summary')) continue;
    const cs=getComputedStyle(el); if(cs.visibility==='hidden'||cs.display==='none'||parseFloat(cs.opacity)===0) continue;
    const txt=[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join(' ').trim(); if(!txt) continue;
    const r=el.getBoundingClientRect(); if(r.width<2||r.height<2) continue;
    if(clip && (r.bottom>clip.bottom-1||r.top<clip.top+1||r.right>clip.right+1||r.left<clip.left-1)) continue;
    const isSvg = el instanceof SVGElement;
    out.push({txt:txt.slice(0,50), col:isSvg?cs.fill:cs.color, fs:parseFloat(cs.fontSize), fw:parseInt(cs.fontWeight)||400,
              x:r.left+sx, y:r.top+sy, w:r.width, h:r.height});
  }
  return out;
}"""
HIDE = "*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important} svg text{fill:transparent!important;stroke:transparent!important}"


def lum(rgb):
    c = np.asarray(rgb, dtype=float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def ratio(a, b):
    a, b = max(a, b), min(a, b)
    return (a + 0.05) / (b + 0.05)


def parse(c):
    m = re.findall(r"[\d.]+", c)
    return [float(x) for x in m[:3]] if m else None


def audit(page, need_aaa=False, full=True, root="body"):
    if full:
        page.evaluate("() => window.scrollTo(0,0)")
        page.wait_for_timeout(120)
    items = page.evaluate(COLLECT, [root, full])
    st = page.add_style_tag(content=HIDE)
    png = page.screenshot(full_page=full)
    st.evaluate("e=>e.remove()")
    img = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
    H, W = img.shape[:2]
    bad, worst = [], 99.0
    for it in items:
        rgb = parse(it["col"])
        if rgb is None:
            continue
        iy = 3 if it["h"] > 12 else 0
        ix = max(3, min(it["h"] / 2, 10)) if it["w"] > 20 and it["h"] > 12 else 0
        x0, y0 = max(int(it["x"] + ix), 0), max(int(it["y"]) + iy, 0)
        x1, y1 = min(int(it["x"] + it["w"] - ix), W), min(int(it["y"] + it["h"]) - iy, H)
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        L = lum(img[y0:y1, x0:x1].reshape(-1, 3))
        lo, hi = np.percentile(L, 2), np.percentile(L, 98)
        lt = float(lum(np.array(rgb)))
        r = min(ratio(lt, lo), ratio(lt, hi))
        large = it["fs"] >= 24 or (it["fs"] >= 18.66 and it["fw"] >= 700)
        need = 7.0 if need_aaa else (3.0 if large else 4.5)
        worst = min(worst, r)
        if r < need:
            bad.append((round(r, 2), need, it["txt"], it["col"], round(it["fs"])))
    return bad, len(items), worst


def audit_dialog(page, root, need_aaa=False):
    page.evaluate(
        "(r)=>document.querySelectorAll(r+' details').forEach(d=>d.open=true)", root
    )  # tabelas tambem
    h = page.evaluate(
        "(r)=>{const b=document.querySelector(r+' .dlg');return [b.scrollHeight,b.clientHeight]}",
        root,
    )
    pos, bad, n, worst = 0, [], 0, 99.0
    while True:
        page.evaluate("(a)=>{document.querySelector(a[0]+' .dlg').scrollTop=a[1]}", [root, pos])
        page.wait_for_timeout(120)
        b, k, w = audit(page, need_aaa, False, root)
        bad += b
        n += k
        worst = min(worst, w)
        if pos + h[1] >= h[0]:
            break
        pos += int(h[1] * 0.8)
    return bad, n, worst


def report(label, res):
    bad, n, worst = res
    print(f"[{label}] {n} leituras | pior contraste {worst:.2f} | falhas: {len(bad)}")
    for x in sorted(bad)[:5]:
        print("     ", x)
    return bad


bad_all = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ("dark", "light"):
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto(URL)
        if pg.evaluate("() => document.documentElement.getAttribute('data-theme')") != scheme:
            pg.click("#theme-toggle")
        bad_all += report(f"{scheme} pagina", audit(pg))
        for i in range(pg.locator("article.card").count()):
            pg.locator("article.card button.open").nth(i).click()
            pg.wait_for_selector("dialog#dlg[open]")
            pg.wait_for_timeout(250)
            bad_all += report(f"{scheme} detalhe {i}", audit_dialog(pg, "#dlg"))
            pg.keyboard.press("Escape")
        pg.click("#gloss-open")
        pg.wait_for_selector("dialog#gloss[open]")
        pg.wait_for_timeout(250)
        bad_all += report(f"{scheme} glossario", audit_dialog(pg, "#gloss"))
        pg.keyboard.press("Escape")
        if scheme == "dark":
            pg.click("#hc-toggle")
            bad_all += report("alto contraste pagina (AAA 7:1)", audit(pg, need_aaa=True))
            for i in (0, 3, 7, 11):
                if i >= pg.locator("article.card").count():
                    continue
                pg.locator("article.card button.open").nth(i).click()
                pg.wait_for_selector("dialog#dlg[open]")
                pg.wait_for_timeout(250)
                bad_all += report(
                    f"alto contraste detalhe {i} (AAA 7:1)", audit_dialog(pg, "#dlg", need_aaa=True)
                )
                pg.keyboard.press("Escape")
    b.close()
print("\nTOTAL DE FALHAS:", len(bad_all))
sys.exit(1 if bad_all else 0)
