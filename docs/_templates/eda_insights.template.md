> Rascunho em linguagem simples, escrito a partir do relatório real de 12/11/2026. **Revise e ajuste.**
> Cada insight tem quatro partes: o que vimos, os números, por que acontece e o que fazemos com isso.
> Termos como *default*, *safra* e *poder de separação* estão explicados no glossário do dashboard e no relatório.

**Em resumo:** analisamos 1.219.050 empréstimos de 1999 a 2023. 13.269 (1,09%) entraram em *default* (deixaram de pagar de forma grave) nos primeiros 24 meses. A nota de crédito é o sinal mais forte. O pior ano foi 2007. Os anos de 2022 e 2023 tiveram mais problemas do que os clientes explicam, e ainda não sabemos o motivo.

### 1. A nota de crédito (FICO) é o melhor sinal
- **O que vimos:** quanto menor a nota, maior o risco.
- **Os números:** 7,22% de default com nota abaixo de 620, contra 0,21% com nota 780 ou mais. É uma diferença de cerca de 34 vezes.
- **Por que acontece:** a nota resume o histórico de pagamentos. Quem já atrasou antes tem mais chance de atrasar de novo.
- **O que fazemos:** a nota será a base do modelo. Quem não tem nota (0,16% dos casos, risco de 2,02%) ganha uma faixa própria, porque se parece com a faixa 660–699.

### 2. Mais dívida e menos entrada significam mais risco
- **O que vimos:** o risco sobe com o peso das dívidas na renda (DTI) e com a parte do imóvel que foi financiada (LTV).
- **Os números:** com dívidas acima de 50% da renda, o default é de 3,47%, o triplo da média (só 3,6% dos empréstimos estão aí). Com mais de 95% do imóvel financiado, 3,04%. Financiar 81–90% ou 91–95% dá o mesmo risco (1,82% e 1,83%).
- **Por que acontece:** parcela pesada e pouca entrada deixam o cliente sem folga para imprevistos.
- **O que fazemos:** agrupamos as faixas de 81% a 95% de financiamento e mantemos as faixas em ordem de risco.

### 3. Faltar uma informação também diz algo
- **O que vimos:** quem não informa o DTI não é um grupo aleatório.
- **Os números:** 7,64% dos empréstimos estão sem DTI e têm 1,48% de default, entre o de quem tem DTI de 41–45% (1,36%) e de 46–50% (1,61%).
- **Por que acontece:** em parte, são refinanciamentos especiais, que não informam esse dado.
- **O que fazemos:** "sem informação" vira uma faixa própria. Não preenchemos com um chute.

### 4. A taxa de juros parece forte, mas parte disso é só o ano
- **O que vimos:** olhando todos os anos juntos, a taxa de juros parece quase tão forte quanto a nota.
- **Os números:** o poder de separação é 0,53 com todos os anos misturados e 0,31 dentro de cada ano. Sobram 59% do poder aparente.
- **Por que acontece:** nos anos de crise os juros eram altos e os defaults também. A taxa "carrega" o ano junto.
- **O que fazemos:** comparamos as informações dentro de cada ano e testamos o modelo com e sem a taxa de juros.

### 5. Nem toda informação funciona em todas as épocas
- **O que vimos:** a nota de crédito funciona sempre. A dívida e o financiamento quase deixam de funcionar depois de 2017.
- **Os números:** o poder do DTI caiu de 0,84 (2009–2011) para 0,11 (2022–2023). O do LTV caiu de 0,90 para 0,07. A nota ficou entre 0,52 e 1,35.
- **Por que acontece (hipótese):** em tempos calmos, o default depende menos de quem pegou o empréstimo e mais do que acontece depois, como economia e imprevistos.
- **O que fazemos:** testamos o modelo em anos que ele não viu no treino e acompanhamos se o poder cai com o tempo.

### 6. Sete informações não ajudam
- **O que vimos:** sete informações têm poder de separação abaixo de 0,02, mesmo comparando dentro de cada ano.
- **Os números:** número de unidades (0,005), primeira casa (0,011), uso do imóvel (0,017), programa especial (0,015), método de avaliação do imóvel (0,009), multa por pagar antes e só juros (zero).
- **Por que acontece:** quase não mudam o comportamento de pagamento, ou todos os empréstimos têm o mesmo valor.
- **O que fazemos:** elas saem do modelo. Duas exceções: o programa HARP parece sem poder na média, mas chega a 0,59 em 2009–2011, porque só existiu nessa época (fica guardado como sinal de época). E o uso do imóvel foi uma surpresa (imóvel de investimento costuma ser mais arriscado): conferimos por época antes de descartar.

### 7. Uma informação funciona como relógio
- **O que vimos:** o método de avaliação do imóvel só passou a ser preenchido a partir de 2020.
- **Os números:** está em branco em 100% dos empréstimos até 2016, em 89% em 2019 e em 0% a partir de 2020.
- **Por que acontece:** o campo foi criado depois, quando a avaliação presencial passou a poder ser dispensada em alguns casos.
- **O que fazemos:** ela fica fora do modelo. Usá-la ensinaria "é um empréstimo recente", e não "é um empréstimo arriscado". A mesma regra vale para qualquer informação que só passa a existir em certo ano.

### 8. 2022–2023: o aumento do risco não vem do perfil dos clientes
- **O que vimos:** os empréstimos de 2022–2023 deram mais default do que o perfil deles prevê.
- **Os números:** em 2012–2017, o default era de 0,51%. Considerando nota, financiamento, dívida e juros ao mesmo tempo, esperaríamos 0,55% em 2022–2023. O real foi 1,37%. **95% do aumento (0,86 ponto percentual) continua sem explicação.**
- **Por que acontece (hipóteses, ainda não provadas):** custos de moradia e juros altos pesando no orçamento, pausas de pagamento que não foram marcadas na base, ou o fato de as safras novas terem só 24 meses de história.
- **O que fazemos:** não tentamos "consertar" isso no modelo. Vamos medir quanto o modelo erra nesses anos e planejar uma recalibração por época.

### 9. Empréstimos que entram tarde na base parecem melhores do que são
- **O que vimos:** alguns empréstimos só aparecem na base meses depois de concedidos.
- **Os números:** os 13.703 que aparecem depois de 12 meses mostram 0,12% de default em 24 meses, contra 1,09% na média. Mas olhando a vida inteira o risco deles é normal (3,88%). Os que aparecem entre 4 e 12 meses (12.649) têm o maior risco da vida (7,18%).
- **Por que acontece:** só vemos quem "sobreviveu" até entrar. Um default grave só acontece a partir do 3º ou 4º mês, então quem entra até o mês 3 não perde nada. Quem entra depois perde o começo, que é a parte mais arriscada.
- **O que fazemos:** tiramos do treino os empréstimos que entram depois do 3º mês.

### 10. Primeiro pagamento fora do padrão não muda o risco
- **O que vimos:** alguns empréstimos têm o primeiro pagamento muito depois do esperado.
- **Os números:** os 5.520 com mais de 8 meses (0,44% do total) têm 1,29% de default em 24 meses, contra 1,08% do padrão.
- **Por que acontece:** em geral são empréstimos modificados ou convertidos, que reiniciam essa data.
- **O que fazemos:** mantemos a regra de excluí-los. A idade deles fica errada e, como o risco é parecido, excluir não distorce o resultado.

### 11. A crise de 2007–2008 concentra os defaults
- **O que vimos:** três anos reúnem cerca de 40% de todos os defaults.
- **Os números:** o pior ano foi 2007, com 4,98% de default em 24 meses. Em 2012–2016 foram entre 0,4% e 0,6%.
- **Por que acontece:** a crise financeira atingiu empréstimos feitos pouco antes dela, com exigências mais frouxas e queda dos preços dos imóveis.
- **O que fazemos:** o treino inclui a crise, senão o modelo nunca veria um período de estresse. Mostramos sempre os resultados por ano, nunca só uma média.

### 12. Como vamos testar o modelo
- **O que vimos:** para saber se um modelo funciona de verdade, ele precisa ser testado em anos que nunca viu.
- **Os números:** treino 1999–2014, validação 2015–2018 e teste 2019–2023. A validação tem menos defaults (cerca de mil), o que torna a medição um pouco menos precisa.
- **Por que essa divisão:** uma crise (2007–2008) fica no treino e a outra (a pandemia) no teste. O teste também inclui a alta de juros de 2022–2023.
- **O que fazemos:** seguimos esse plano. A safra 2024 ainda não tem 24 meses de história e fica só para acompanhamento. Limitação conhecida: a janela de 24 meses de anos vizinhos se sobrepõe no calendário.

## Decisões que saem daqui (copie para `docs/decision_log.md`)
- **D-007:** mantemos a exclusão de primeiro pagamento fora de 0–8 meses. Os excluídos têm risco parecido.
- **D-009:** o método de avaliação do imóvel fica fora do modelo (é um relógio). O `vantage_score_4` já foi removido.
- **D-010:** empréstimos que entram na base depois do 3º mês ficam fora do treino.
- **D-011:** escolhemos as informações do modelo comparando dentro de cada ano, e não pelo número agregado.
- **D-012:** divisão dos dados: treino 1999–2014, validação 2015–2018, teste 2019–2023.
