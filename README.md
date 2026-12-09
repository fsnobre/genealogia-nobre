# Genealogia Nobre

Um guia prático para começar e conduzir um estudo de genealogia familiar com agentes de IA
(**Claude Code, Codex, Gemini/Antigravity ou similares**), com método, fontes citadas,
validação cruzada e privacidade.

O guia foi destilado de um projeto de pesquisa real que evolui há meses com múltiplos agentes
trabalhando juntos. Ele não traz dados de nenhuma família — só o método e as lições aprendidas.

## Como usar

1. Crie uma pasta vazia para a sua pesquisa (por exemplo `~/genealogia`) e copie o
   [`GUIA.md`](GUIA.md) para dentro dela.
2. Abra o seu agente de IA nessa pasta (Claude Code, Codex, Gemini/Antigravity ou equivalente) e diga:

   > Leia o GUIA.md e siga a seção 11: faça a entrevista inicial comigo e monte o repositório.

3. O agente vai perguntar o que você já sabe da família, quais documentos você tem em casa e
   qual é o seu objetivo. Depois cria a estrutura, as regras (`AGENTS.md`), o painel de pontas
   abertas (`docs/STATUS.md`) e os primeiros registros de pesquisa.

O repositório da **sua** pesquisa deve ser **privado**. Os dados da família (imagens, GEDCOM,
árvore, lotes) ficam fora do git, numa pasta com backup.

## O que tem no guia

| Seção | Assunto |
|---|---|
| 0 | Princípios: fato só do original, identidade por relações, incerteza explícita, validação cruzada |
| 1 | Arquitetura: árvore (Gramps), acervo de pesquisa, cache de livros e repositório separados |
| 2 | Entrevista inicial |
| 3 | Estrutura do repositório e do acervo, `.gitignore` |
| 4 | Privacidade (LGPD), fronteira de saída e limites de raspagem |
| 5 | Condução da pesquisa: ordem, registros, leitura de manuscritos, política de transcrição, citação e validação cruzada |
| 6 | Fontes por origem: Brasil, Portugal, Itália, Espanha, Alemanha, Japão, Oriente Médio |
| 7 | Continuidade entre sessões: `PROJECT_MAP.md`, `STATUS.md` (pontas abertas e elos frágeis), diário e handoffs |
| 8 | Gravar na árvore com segurança: lotes verificados, mídia, mapa, cronologia gerada e espelhamento |
| 9 | Ferramentas, transcrição em lote com subagentes paralelos e eficiência de contexto |
| 10 | O que nunca fazer |
| 11 | Checklist da primeira tarefa |
