from credit_risk.reportlib import read_manual

PH = "_(a preencher)_"


def test_missing_or_empty_file_returns_placeholder(tmp_path):
    assert read_manual(tmp_path / "nao_existe.md", PH) == PH
    empty = tmp_path / "vazio.md"
    empty.write_text("  \n\n", encoding="utf-8")
    assert read_manual(empty, PH) == PH


def test_existing_text_is_used_and_normalized(tmp_path):
    f = tmp_path / "c.md"
    f.write_bytes("\n### Titulo\r\ntexto com acentuação\r\n\r\n".encode())
    assert read_manual(f, PH) == "### Titulo\ntexto com acentuação"


def test_mojibake_is_repaired_and_legit_text_is_untouched(tmp_path, capsys):
    from credit_risk.reportlib import fix_mojibake

    original = "Relatório de EDA: avaliação, observação, não, é, ã, ç — “aspas”"
    undefined = (
        0x81,
        0x8D,
        0x8F,
        0x90,
        0x9D,
    )  # sem mapeamento no cp1252: o Windows os mantem como U+0081...
    broken = "".join(
        chr(b) if b in undefined else bytes([b]).decode("cp1252") for b in original.encode("utf-8")
    )
    assert broken != original and "Ã" in broken
    assert fix_mojibake(broken) == (original, True)
    for ok in ("SÃO PAULO e AÇÃO", "texto simples", original, "Ã sozinho"):
        assert fix_mojibake(ok) == (ok, False)  # nada a reparar
    f = tmp_path / "c.md"
    f.write_text(broken, encoding="utf-8")
    assert read_manual(f, PH) == original
    assert "codificacao quebrada" in capsys.readouterr().out
