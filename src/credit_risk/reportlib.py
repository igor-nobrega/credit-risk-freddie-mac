"""Utilitarios dos geradores de relatorio."""

from __future__ import annotations

import re
from pathlib import Path

# "Ã" seguido de um caractere de continuacao UTF-8 lido como cp1252 ("Ã©", "Ã§", "Ã£"...). "ÃO" (SÃO) NAO casa.
_MOJIBAKE = re.compile(
    "[ÃÂâ][\u0080-\u00bf\u2018-\u203a\u0152\u0153\u0160\u0161\u0178\u017d\u017e\u0192\u02c6\u02dc\u2122\u20ac]"
)


def fix_mojibake(text: str) -> tuple[str, bool]:
    """Repara texto UTF-8 que foi lido como cp1252 e salvo de novo (ex.: `Get-Content` do Windows PowerShell 5.1).

    Retorna (texto, foi_reparado). So repara se o reparo for possivel e reduzir os sinais de corrupcao.
    """
    if not _MOJIBAKE.search(text):
        return text, False
    try:  # bytes sem mapeamento no cp1252 (0x81, 0x8D, 0x8F, 0x90, 0x9D): o Windows os mantem como U+0081...
        raw = b"".join(
            c.encode("cp1252") if c.encode("cp1252", errors="ignore") else bytes([ord(c)])
            for c in text
        )
        fixed = raw.decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError, ValueError):
        return text, False
    return (
        (fixed, True)
        if len(_MOJIBAKE.findall(fixed)) < len(_MOJIBAKE.findall(text))
        else (text, False)
    )


def read_manual(path: str | Path, placeholder: str) -> str:
    """Texto escrito a mao que sobrevive a regeneracao do relatorio (e a arquivos com codificacao quebrada).

    Se o arquivo existir e tiver conteudo, devolve-o (sem espacos nas pontas); senao, o placeholder.
    """
    p = Path(path)
    if p.exists():
        with p.open("r", encoding="utf-8", newline=None) as f:  # newline=None: CRLF vira \n
            text = f.read().strip()
        text, repaired = fix_mojibake(text)
        if repaired:
            print(
                f"AVISO: {p} tinha codificacao quebrada (UTF-8 lido como ANSI); corrigido na leitura. Salve-o como UTF-8."
            )
        if text:
            return text
    return placeholder
