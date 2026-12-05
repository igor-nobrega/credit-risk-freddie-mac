# Testes de navegador do dashboard (opcional, só para desenvolvimento)

Estes scripts abrem o dashboard num Chromium real (Playwright) e verificam:
- `qa_dashboard.py`: todos os cartões e janelas de detalhe, botões de acessibilidade (tamanho do texto, alto contraste, tema),
  persistência das preferências, teclado, celular, console sem erros, nenhum recurso externo, e o verificador axe-core.
- `qa_contrast.py`: **medição de contraste por pixel**. Esconde o texto, fotografa o fundo real (inclusive o vidro desfocado) atrás
  de cada elemento e calcula o pior contraste WCAG. O axe-core não consegue avaliar fundos translúcidos; esta medição consegue.

Requisitos (fora do projeto): `pip install playwright pillow numpy`, `playwright install chromium` e `npm install axe-core`
(defina `AXE_JS` com o caminho do `axe.min.js`). Não faz parte do `uv sync` nem da CI.

Uso: `python tools/dashboard_qa/qa_dashboard.py caminho/do/dashboard.html pasta_de_capturas`
