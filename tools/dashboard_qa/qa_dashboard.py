"""QA funcional e de acessibilidade do dashboard (ver LEIA-ME.md). Uso: python qa_dashboard.py dashboard.html pasta_saida"""

import os
import sys

from playwright.sync_api import sync_playwright

URL = "file://" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/preview_eda.html")
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/qa"
AXE = open(
    os.environ.get("AXE_JS", "/tmp/axe/node_modules/axe-core/axe.min.js"), encoding="utf-8"
).read()
os.makedirs(OUT, exist_ok=True)
problems = []


def axe(page, label, rules=None):
    page.evaluate(AXE)
    opts = {
        "runOnly": {
            "type": "tag",
            "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"],
        }
    }
    if rules:
        opts = {"runOnly": {"type": "rule", "values": rules}}
    res = page.evaluate("opts => axe.run(document, opts)", opts)
    for x in res["violations"]:
        problems.append(
            f"[axe:{label}] {x['id']} ({x['impact']}) x{len(x['nodes'])}: {x['nodes'][0]['html'][:140]}"
        )
    print(f"axe[{label}]: {len(res['violations'])} violacao(oes), {len(res['passes'])} regras ok")


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, color_scheme="dark")
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL)
    page.wait_for_load_state("load")
    page.screenshot(path=f"{OUT}/01_topo_escuro.png")
    axe(page, "pagina-escuro")
    n_cards = page.locator("article.card").count()
    print("cartoes:", n_cards)
    for i in range(n_cards):  # abre cada detalhe
        btn = page.locator("article.card button.open").nth(i)
        btn.scroll_into_view_if_needed()
        btn.click()
        page.wait_for_selector("dialog#dlg[open]")
        title = page.locator("#dlg-title").inner_text()
        svgs = page.locator("#dlg-body svg.chart").count()
        tbls = page.locator("#dlg-body table.data").count()
        if svgs < 1 or tbls < 1:
            problems.append(f"detalhe {i} '{title}': svg={svgs} tabelas={tbls}")
        ow = page.evaluate(
            "() => { const d=document.querySelector('#dlg .dlg'); return d.scrollWidth - d.clientWidth }"
        )
        if ow > 2:
            problems.append(f"detalhe {i} '{title}': overflow horizontal {ow}px")
        if i in (0, 3, 7, 11):
            page.screenshot(path=f"{OUT}/10_detalhe_{i}.png")
        if i in (0, 5):
            axe(page, f"detalhe-{i}-escuro")
        page.keyboard.press("Escape")
        page.wait_for_selector("dialog#dlg:not([open])", state="attached")
        focused = page.evaluate("() => document.activeElement && document.activeElement.className")
        if "open" not in (focused or ""):
            problems.append(f"detalhe {i}: foco nao voltou ao botao (foco em '{focused}')")
    for _ in range(3):  # fonte (A+ desativa no maximo)
        page.click("#fs-inc")
    fs = page.evaluate("() => getComputedStyle(document.documentElement).fontSize")
    ow = page.evaluate(
        "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    print("fonte maxima:", fs, "| overflow horizontal da pagina:", ow)
    if fs != "24px" or ow > 2:
        problems.append(f"fonte maxima {fs}, overflow {ow}")
    page.screenshot(path=f"{OUT}/20_fonte_150.png")
    page.click("#fs-reset")
    if page.evaluate("() => getComputedStyle(document.documentElement).fontSize") != "16px":
        problems.append("reset de fonte falhou")
    page.click("#hc-toggle")
    if page.evaluate("() => document.documentElement.getAttribute('data-contrast')") != "high":
        problems.append("alto contraste nao ligou")
    page.screenshot(path=f"{OUT}/30_alto_contraste.png")
    axe(page, "pagina-alto-contraste")
    page.locator("article.card button.open").nth(0).click()
    page.wait_for_selector("dialog#dlg[open]")
    page.screenshot(path=f"{OUT}/31_alto_contraste_detalhe.png")
    page.keyboard.press("Escape")
    page.click("#hc-toggle")
    page.click("#theme-toggle")
    page.screenshot(path=f"{OUT}/40_tema_claro.png")
    axe(page, "pagina-claro")
    page.locator("article.card button.open").nth(min(7, n_cards - 1)).click()
    page.wait_for_selector("dialog#dlg[open]")
    page.screenshot(path=f"{OUT}/41_claro_detalhe.png")
    page.keyboard.press("Escape")
    page.click("#gloss-open")
    page.wait_for_selector("dialog#gloss[open]")
    page.screenshot(path=f"{OUT}/50_glossario.png")
    page.keyboard.press("Escape")
    page.click("#hc-toggle")
    page.click("#fs-inc")
    get = "() => [document.documentElement.getAttribute('data-contrast'), document.documentElement.style.fontSize, document.documentElement.getAttribute('data-theme')]"
    antes = page.evaluate(get)
    page.reload()
    page.wait_for_load_state("load")
    depois = page.evaluate(get)
    print("antes/apos recarregar:", antes, depois)
    if depois != antes or depois[0] != "high" or depois[1] != "115%":
        problems.append(f"preferencias nao persistiram: {antes} -> {depois}")
    m = b.new_context(viewport={"width": 390, "height": 800}).new_page()
    m.goto(URL)
    m.screenshot(path=f"{OUT}/60_mobile.png")
    if (
        m.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        > 2
    ):
        problems.append("mobile: overflow horizontal")
    k = ctx.new_page()
    k.goto(URL)
    k.keyboard.press("Tab")
    if k.evaluate("() => document.activeElement.className") != "skip":
        problems.append("primeiro Tab nao vai para o skip link")
    ext = page.evaluate(
        "() => performance.getEntriesByType('resource').map(r=>r.name).filter(n=>!n.startsWith('file:'))"
    )
    if ext:
        problems.append(f"recursos externos: {ext}")
    if errors:
        problems.append(f"erros de console: {errors[:3]}")
    b.close()
print("\nPROBLEMAS:", len(problems))
for x in problems:
    print(" -", x)
sys.exit(1 if problems else 0)
