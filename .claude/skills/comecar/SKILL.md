---
name: comecar
description: Primeira conversa com quem acabou de baixar o kit. Prepara a pasta, entrevista a pessoa, traz a árvore do FamilySearch ou de outro lugar e abre o site. Use quando a pessoa disser «vamos começar» ou quando não existir minha-familia/arvore.json.
---

# Começar

Uma etapa por vez, conversando. A pessoa deve ver a própria árvore na tela ainda na primeira sessão.

## 1. Preparar

1. Veja o sistema e se há Python 3.10 ou mais novo (`py -3 --version`, `python --version`, `python3 --version`). Se faltar,
   siga «Sem Python?» no `AGENTS.md`.
2. Confira se a pasta é a certa: precisa ter `abrir.py`. Se estiver dentro de um ZIP ou de uma pasta temporária, peça para
   extrair num lugar definitivo.
3. `python ferramentas/arvore.py iniciar --titulo "Família de …"`.
4. Explique em três frases: tudo fica em `minha-familia`; o que você lê é enviado à Anthropic para poder responder; e nada
   vai para a internet pública.

## 2. Conversar

Uma pergunta por mensagem. Aceite «não sei».

1. Como você se chama, e de quem quer partir: de você ou de um filho?
2. Quem são seus pais e avós? Nomes completos, datas e lugares aproximados, quem já morreu.
3. O que já existe: FamilySearch, outra árvore, certidões, fotos, cartas, uma tia que sabe tudo?
4. De onde a família veio, pelo que contam?
5. O que mais quer descobrir? Isso define a primeira pesquisa.
6. Há assunto que prefere deixar fora do site?

## 3. Pôr na árvore

**Se há FamilySearch,** siga `docs/FAMILYSEARCH.md`. Para árvore pequena, comece pelas imagens da tela.

- Com GEDCOM: `arvore.py importar minha-familia/entrada/ARQUIVO.ged --origem FamilySearch --inicial "Nome"`. Só funciona
  com a árvore vazia; depois disso, use `comparar` e lotes. Leia os avisos e conte os que importam.
- Com imagens da tela: leia, mostre a lista de pessoas e parentescos, espere a correção e lance por lote. Fonte:
  «Árvore do FamilySearch», `prova` `arvore`, `desconhecido`, `direta`, confiança 1. Ponha o código da pessoa em `familysearch`.
- Confira se vieram as pessoas vivas e as ligações mais recentes. Costumam faltar.

**Se não há,** lance o que a pessoa contou: fonte «Relato de …», `autoral`, `primario` ou `secundario`, `direta`, confiança 2.

Marque `raizes` com a pessoa de partida (`--inicial` faz isso na importação). Lançar: `.claude/skills/lancar-na-arvore/SKILL.md`.

## 4. Mostrar

1. `arvore.py conferir`, `arvore.py pontas`.
2. `python abrir.py` em segundo plano. Diga o que olhar: o leque, e a página **Pesquisa**, com o que falta.
3. Explique por que quase tudo aparece como não confirmado: ainda não vimos os documentos.

## 5. Deixar o próximo passo

Proponha **um** documento, o mais próximo do presente e mais fácil de obter. Em geral é uma certidão que alguém da família
tem na gaveta ou a que já está anexada no FamilySearch. Escreva o começo do `DIARIO.md` e faça a primeira `copia`.
