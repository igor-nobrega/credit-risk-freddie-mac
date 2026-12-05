<!-- layout: eda-report v7 -->
# Relatório de EDA: o que os dados mostram sobre quem deixa de pagar

*Gerado em 05/12/2026 17:30 por `uv run poe eda-report`. Só números agregados.* **Versão interativa, com gráficos e explicações:** [`dashboard_eda.html`](dashboard_eda.html) (abra no navegador).

## Em 1 minuto
- Analisamos **1.219.050 empréstimos imobiliários** dos EUA, concedidos de 1999 a 2023. **13.269** deles (1,09%) entraram em *default* (deixaram de pagar de forma grave) nos primeiros 24 meses.
- A **nota de crédito (FICO)** é o sinal mais forte: o risco é cerca de 34 vezes maior na pior faixa que na melhor.
- O pior ano foi **2007** (4,98%). Três anos (2006–2008) concentram 40% dos defaults.
- **2022–2023** tiveram mais defaults do que o perfil dos clientes explica. A causa ainda é desconhecida.
- Uma informação (método de avaliação do imóvel) funciona como **relógio**: só existe a partir de 2020. Ela fica fora do modelo.
- Divisão para testar o modelo: **treino 1999–2014** (com a crise financeira), **validação 2015–2018** e **teste 2019–2023** (com a pandemia).

## Como ler os termos
| Termo | O que quer dizer |
|---|---|
| **Default** | Deixar de pagar de forma grave: 3 meses ou mais de atraso, ou perda registrada. Não contamos atrasos protegidos por pausa de pagamento, desastre ou adiamento autorizado. |
| **Safra (ano)** | O ano em que o empréstimo foi concedido. |
| **FICO** | Nota de crédito de 300 a 850. Quanto maior, melhor o histórico de pagamentos. |
| **DTI** | Quanto da renda vai para pagar dívidas. |
| **LTV** | Quanto do valor do imóvel foi financiado. 80% = entrada de 20%. |
| **Poder de separação (IV)** | Quanto uma informação ajuda a separar quem paga em dia de quem não paga. Abaixo de 0,02: não ajuda; 0,02–0,1: pouco; 0,1–0,3: moderado; 0,3–0,5: forte; acima de 0,5: muito forte. |
| **IV dentro do ano** | O mesmo cálculo feito ano a ano. Evita confundir 'a informação ajuda' com 'a informação só mostra o ano'. |

## 1. Quais informações ajudam a separar bons e maus pagadores?
Cada informação recebe uma nota de poder. Mostramos duas: misturando todos os anos e **dentro de cada ano**. Quando a segunda é bem menor, parte do poder aparente era só o ano. Ambas já descontam o ruído de amostra.

| Informação | Poder (todos os anos) | Poder (dentro do ano) | Nível | Em todas as épocas? |
|---|---|---|---|---|
| Nota de crédito (FICO) | 1,040 | 0,951 | muito forte | funciona em todas as épocas |
| Quanto foi financiado do imóvel (LTV) | 0,254 | 0,363 | forte | funciona na maioria das épocas |
| Taxa de juros | 0,529 | 0,311 | forte | confundida com a época |
| Peso das dívidas na renda (DTI) | 0,249 | 0,266 | moderado | funciona em todas as épocas |
| Número de tomadores | 0,196 | 0,200 | moderado | funciona em todas as épocas |
| Seguro hipotecário (MI) | 0,160 | 0,188 | moderado | funciona em poucas épocas |
| Estado do imóvel | 0,073 | 0,146 | moderado | funciona na maioria das épocas |
| Programa de refinanciamento (HARP) | 0,007 | 0,095 | fraco | poder escondido na média |
| Canal de venda | 0,189 | 0,091 | fraco | confundida com a época |
| Finalidade do empréstimo | 0,022 | 0,050 | fraco | funciona em poucas épocas |
| Valor do empréstimo | 0,007 | 0,047 | fraco | poder escondido na média |
| Tipo de imóvel | 0,028 | 0,024 | fraco | funciona em poucas épocas |
| Uso do imóvel | 0,004 | 0,017 | sem poder | — |
| Programa especial | 0,006 | 0,015 | sem poder | — |
| Primeira casa própria | 0,003 | 0,011 | sem poder | — |
| Método de avaliação do imóvel | 0,037 | 0,009 | sem poder | confundida com a época |
| Número de unidades | 0,004 | 0,005 | sem poder | — |
| Multa por pagar antes | 0,000 | 0,000 | sem poder | — |
| Só juros (IO) | 0,000 | 0,000 | sem poder | — |

![Default por faixa](../reports/figures/eda_default_by_feature.png)

## 2. Como o risco muda com as informações mais fortes
### Nota de crédito (FICO)
| Faixa | Empréstimos | Defaults | Taxa de default | Vezes a média |
|---|---|---|---|---|
| < 620 | 22.896 | 1.654 | 7,22% | 6,6x |
| 620–659 | 73.285 | 2.995 | 4,09% | 3,8x |
| 660–699 | 164.117 | 3.435 | 2,09% | 1,9x |
| 700–739 | 256.237 | 2.755 | 1,08% | 1,0x |
| 740–779 | 359.663 | 1.661 | 0,46% | 0,4x |
| ≥ 780 | 340.875 | 729 | 0,21% | 0,2x |
| sem informação | 1.977 | 40 | 2,02% | 1,9x |

### Peso das dívidas na renda (DTI)
| Faixa | Empréstimos | Defaults | Taxa de default | Vezes a média |
|---|---|---|---|---|
| ≤ 20 | 138.884 | 613 | 0,44% | 0,4x |
| 21–30 | 283.617 | 1.794 | 0,63% | 0,6x |
| 31–40 | 355.712 | 3.520 | 0,99% | 0,9x |
| 41–45 | 187.218 | 2.555 | 1,36% | 1,3x |
| 46–50 | 116.345 | 1.871 | 1,61% | 1,5x |
| > 50 | 44.195 | 1.535 | 3,47% | 3,2x |
| sem informação | 93.079 | 1.381 | 1,48% | 1,4x |

### Quanto foi financiado do imóvel (LTV)
| Faixa | Empréstimos | Defaults | Taxa de default | Vezes a média |
|---|---|---|---|---|
| ≤ 60 | 302.601 | 1.461 | 0,48% | 0,4x |
| 61–70 | 174.681 | 1.574 | 0,90% | 0,8x |
| 71–80 | 465.017 | 4.685 | 1,01% | 0,9x |
| 81–90 | 121.292 | 2.209 | 1,82% | 1,7x |
| 91–95 | 114.257 | 2.089 | 1,83% | 1,7x |
| > 95 | 41.162 | 1.251 | 3,04% | 2,8x |
| sem informação | 40 | 0 | 0,00% | 0,0x |

### Taxa de juros
| Faixa | Empréstimos | Defaults | Taxa de default | Vezes a média |
|---|---|---|---|---|
| < 3 | 62.957 | 143 | 0,23% | 0,2x |
| 3–3.99 | 219.119 | 706 | 0,32% | 0,3x |
| 4–4.99 | 321.411 | 1.795 | 0,56% | 0,5x |
| 5–5.99 | 239.846 | 2.460 | 1,03% | 0,9x |
| 6–6.99 | 239.755 | 5.001 | 2,09% | 1,9x |
| ≥ 7 | 135.962 | 3.164 | 2,33% | 2,1x |

## 3. Nota de crédito e financiamento, época por época

![Nota e financiamento por época](../reports/figures/eda_fico_ltv_heatmap.png)

## 4. Por que 2022–2023 tiveram mais defaults?
Comparamos 2022–2023 com 2012–2017 **dando aos clientes de hoje o mesmo risco por perfil que os de antes tinham**. Se o aumento viesse só de clientes mais arriscados, a taxa esperada seria próxima da observada.

| Perfil considerado | Referência 2012–2017 | Esperado em 2022–2023 | Observado em 2022–2023 | Parte do aumento NÃO explicada |
|---|---|---|---|---|
| taxa de juros apenas | 0,51% | 0,63% | 1,37% | 86% |
| fico + ltv | 0,51% | 0,51% | 1,37% | 100% |
| fico + ltv + dti | 0,51% | 0,48% | 1,37% | 104% |
| fico + ltv + dti + taxa | 0,51% | 0,55% | 1,37% | 95% |

**Conclusão:** mesmo considerando nota, financiamento, dívida e juros ao mesmo tempo, **95% do aumento (+0,86 ponto percentual) continua sem explicação**. Não é o perfil dos clientes. Hipóteses: custos de moradia e juros altos, pausas de pagamento não marcadas, ou o fato de as safras novas terem só 24 meses de história.

![Perfil e risco por ano](../reports/figures/eda_vintage_mix_vs_risk.png)

## 5. Uma informação que funciona como relógio
O método de avaliação do imóvel está em branco até 2016 e passa a existir a partir de 2020. Se o modelo a usasse, aprenderia 'é um empréstimo recente', e não 'é um empréstimo arriscado'.

| Ano | Empréstimos | Sem a informação | Default em 24 meses |
|---|---|---|---|
| 1999 | 45.289 | 100,0% | 0,95% |
| 2000 | 46.520 | 100,0% | 1,55% |
| 2001 | 48.430 | 100,0% | 1,14% |
| 2002 | 48.615 | 100,0% | 0,88% |
| 2003 | 48.571 | 100,0% | 0,43% |
| 2004 | 48.429 | 100,0% | 0,79% |
| 2005 | 48.435 | 100,0% | 1,06% |
| 2006 | 47.327 | 100,0% | 1,98% |
| 2007 | 47.662 | 100,0% | 4,98% |
| 2008 | 49.524 | 100,0% | 3,99% |
| 2009 | 49.668 | 100,0% | 0,63% |
| 2010 | 49.603 | 100,0% | 0,69% |
| 2011 | 49.361 | 100,0% | 0,64% |
| 2012 | 48.937 | 100,0% | 0,57% |
| 2013 | 48.383 | 100,0% | 0,47% |
| 2014 | 48.651 | 100,0% | 0,49% |
| 2015 | 48.358 | 100,0% | 0,44% |
| 2016 | 49.459 | 100,0% | 0,47% |
| 2017 | 49.304 | 99,1% | 0,62% |
| 2018 | 49.060 | 96,9% | 0,60% |
| 2019 | 49.719 | 89,1% | 0,45% |
| 2020 | 49.929 | 0,0% | 0,35% |
| 2021 | 49.937 | 0,0% | 0,43% |
| 2022 | 49.954 | 0,0% | 1,30% |
| 2023 | 49.925 | 0,0% | 1,45% |

## 6. Empréstimos que entram tarde na base, e primeiro pagamento fora do padrão
### Tempo até o empréstimo aparecer na base
Quem só aparece depois de 12 meses mostra default baixo em 24 meses, mas risco normal ao longo da vida: o começo dele não foi visto. Um default grave não acontece antes do 3º ou 4º mês, então **retiramos do treino quem entra depois do 3º mês**.

| Grupo | Empréstimos | % do total | Default em 24 meses | Default em qualquer momento |
|---|---|---|---|---|
| entra com 0 meses | 1.087.677 | 87,02% | 1,10% | 4,14% |
| 1 mês | 105.075 | 8,41% | 0,94% | 4,13% |
| 2 a 3 meses | 30.858 | 2,47% | 1,29% | 5,10% |
| 4 a 12 meses | 12.649 | 1,01% | 1,19% | 7,18% |
| mais de 12 meses | 13.703 | 1,10% | 0,12% | 3,88% |

### Prazo até o primeiro pagamento
Os de primeiro pagamento fora do padrão têm risco parecido com os demais: excluí-los não distorce o resultado.

| Grupo | Empréstimos | % do total | Default em 24 meses | Default em qualquer momento |
|---|---|---|---|---|
| 0 a 5 meses (normal) | 1.242.987 | 99,44% | 1,08% | 4,20% |
| 6 a 8 meses | 1.455 | 0,12% | 1,10% | 3,02% |
| mais de 8 meses | 5.520 | 0,44% | 1,29% | 3,75% |

## 7. Como vamos testar o modelo
Ele aprende com o passado e é testado em anos que nunca viu. Uma crise (2007–2008) fica no treino e outra (pandemia) no teste.

| Período | Anos | Empréstimos | Defaults | Taxa de default |
|---|---|---|---|---|
| Treino | 1999–2014 | 773.405 | 10.242 | 1,32% |
| Validação | 2015–2018 | 196.181 | 1.043 | 0,53% |
| Teste | 2019–2023 | 249.464 | 1.984 | 0,80% |

## 8. Conclusões da análise
> Rascunho escrito a partir do relatório de EDA executado nos dados reais (versão anterior à exclusão de entrada tardia).
> **Revise e ajuste.** Os números vão mudar um pouco na próxima execução (ver insight 8). Formato: Observação → Evidência → Por quê → Implicação.

### 1. O FICO é o principal discriminador, com gradiente monótono
- **Evidência:** a taxa de default em 24 meses vai de 7,09% (FICO < 620) a 0,21% (≥ 780), um fator de ~34 (lift 6,57 contra 0,20). IV agregado = 1,04.
- **Por quê:** o score resume o histórico de crédito do tomador.
- **Implicação:** variável central do scorecard. Usar faixas monótonas e uma faixa própria para "sem FICO" (0,16% dos loans, risco 1,96%, parecido com a faixa 660-699).

### 2. DTI e LTV elevam o risco, mas as faixas altas se parecem
- **Evidência:** DTI > 50 chega a 3,43% (lift 3,18) com só 3,64% dos loans; LTV > 95 chega a 2,98%. As faixas de LTV 81-90 e 91-95 são praticamente iguais (1,81% e 1,82%).
- **Implicação:** o binning deve agrupar LTV 81-95 e respeitar monotonicidade; o risco só se separa de verdade acima de 95 (loans HARP e de LTV extremo).

### 3. DTI ausente não é aleatório
- **Evidência:** 7,65% dos loans não têm DTI e têm risco de 1,47% (lift 1,36), entre as faixas 41-45 e 46-50.
- **Implicação:** manter "DTI ausente" como categoria própria no WoE, em vez de imputar. O flag `dti_was_missing` já existe na silver.

### 4. A taxa de juros discrimina, mas o IV agregado exagera
- **Evidência:** o risco sobe de 0,23% (taxa < 3%) a 2,28% (≥ 7%) e o IV agregado é 0,525. A taxa embute o preço do risco **e** a época (vintages de 2000, 2006-2008 e 2022-2023 têm taxas altas).
- **Implicação:** decidir por `IV_intra_vintage` e pela razão intra/agregado do relatório novo, não pelo agregado. Se a taxa se confirmar como proxy de época, tratá-la como variável de mercado com cuidado no split temporal.

### 5. Várias variáveis não têm poder
- **Evidência:** `upb_band`, `harp_indicator`, `special_eligibility_program`, `number_of_units`, `occupancy_status`, `first_time_homebuyer_flag` e `prepayment_penalty_flag` têm IV ≤ 0,007, e `io_indicator` tem uma única faixa (constante).
- **Implicação:** candidatas a remoção. O fato de `occupancy_status` não ter poder é contraintuitivo (imóveis de investimento costumam ser mais arriscados): checar por era antes de descartar.

### 6. `property_valuation_method` é um relógio, não uma variável de risco
- **Evidência:** a ausência é 100% de 1999 a 2016, 99,11% em 2017, 96,97% em 2018, 89,11% em 2019 e **0% de 2020 em diante**. O IV de 0,036 é espúrio.
- **Implicação:** excluir do scorecard (D-009 confirmada). O mesmo raciocínio vale para qualquer variável cuja disponibilidade mude no tempo.

### 7. O perfil de originação não explica o excesso de 2022-2023
- **Evidência:** controlando por FICO × LTV, a taxa esperada para 2022-2023 seria 0,51% (base 2012-2017: 0,50%) e a observada é 1,37%. O efeito do perfil é +0,01 p.p. e o residual é **+0,87 p.p.**
- **Por quê (hipóteses):** macro (juros e custos de moradia), assistência não marcada, ou DTI e taxa de juros, que não entraram nessa primeira padronização. A versão nova do relatório controla DTI e taxa de forma aninhada.
- **Implicação:** o scorecard deve manter bom *ranking* nessas safras, mas provavelmente descalibrar. Planejar recalibração por época e monitorar PSI.

### 8. Entrada tardia é viés de sobrevivente
- **Evidência:** loans cuja primeira linha de performance tem idade > 12 (13.703) mostram 24m = 0,12%, contra 1,08% na média, mas "alguma vez" = 3,88%, normal. Os de idade 4 a 12 (12.649) têm a maior taxa "alguma vez": 7,18%.
- **Por quê:** a vida inicial desses empréstimos não foi observada, e um default 90+ só pode ocorrer a partir do 3º ou 4º mês. Quem entra até a idade 3 não perde nenhum default.
- **Implicação:** excluir `first_row_age > 3` do treino (D-010; 26.352 loans, 2,1%).

### 9. A regra do primeiro pagamento é segura
- **Evidência:** os loans com primeiro pagamento > 8 meses após o trimestre do `loan_id` (5.520) têm 24m = 1,29% e "alguma vez" = 3,75%; a faixa 6-8 (1.455) tem 1,10% e 3,02%; o normal (0-5) tem 1,08% e 4,20%.
- **Implicação:** o risco é parecido, então a exclusão não distorce a taxa. Manter a regra 0-8 (D-007 confirmada).

### 10. Os eventos se concentram na crise
- **Evidência:** cerca de 40% dos defaults de 24 meses estão em três vintages (2006: 968, 2007: 2.449, 2008: 1.987, de 13.499 antes das exclusões).
- **Implicação:** o split out-of-time precisa manter a crise no treino, senão o modelo nunca vê estresse. Reportar métricas **por vintage** e nunca usar split aleatório.

### 11. Muitas faixas inflam o IV por ruído
- **Evidência:** `property_state` tem 54 faixas e IV agregado de 0,077. Por vintage (~200 defaults em safras benignas) o ruído amostral esperado passa de 0,2.
- **Implicação:** o relatório novo subtrai esse ruído (IV corrigido). Para estado, preferir agrupamentos por risco (regiões ou clusters) em vez de 54 dummies.

### 12. Canal, número de mutuários e MI são candidatos médios
- **Evidência:** `number_of_borrowers` (IV 0,196), `channel` (0,187) e `mi_band` (0,162).
- **Implicação:** `mi_band` tende a ser colinear com LTV: checar correlação antes de incluir os dois.

## Decisões decorrentes (copie para `docs/decision_log.md`)
- **D-007 (confirmada pela EDA):** manter a exclusão de 1º pagamento fora de 0-8 meses; os loans excluídos têm risco parecido com os demais.
- **D-009 (confirmada):** `property_valuation_method` fora do scorecard (proxy de época); `vantage_score_4` removida.
- **D-010 (nova):** excluir do treino loans com `first_row_age > 3` (entrada tardia, viés de sobrevivente). Já implementado em `excluded_reason = 'late_entry'`.
- **D-011 (nova):** selecionar variáveis por IV corrigido do ruído e por IV intra-vintage, não pelo IV agregado.
