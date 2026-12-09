# Genealogia Nobre

Um guia prático e modelo pronto para começar e conduzir um estudo de genealogia familiar com
agentes de IA (**Claude Code, Codex, Gemini/Antigravity ou similares**), com método, fontes
citadas, validação cruzada e privacidade.

O guia foi destilado de um projeto de pesquisa real que evolui há meses com múltiplos agentes
trabalhando juntos. Ele não traz dados de nenhuma família — só o método e as lições aprendidas.

## Como começar

O repositório já vem com [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) e
[`.gitignore`](.gitignore) prontos para inicialização automática. Escolha uma das duas formas:

### Opção 1 — Recomendada (pelo GitHub, com um clique)

1. Clique em **Use this template → Create a new repository**.
2. Dê um nome para a sua pesquisa (por exemplo `minha-genealogia`) e marque **Private**.
   > ⚠️ **Não use Fork:** no GitHub, um fork de repositório público é sempre público.
3. Clone o seu repositório privado, abra o seu agente de IA nessa pasta (Claude Code, Codex,
   Gemini/Antigravity ou equivalente) e diga apenas:

   > Vamos começar.

### Opção 2 — Clonando direto na sua máquina

```bash
git clone https://github.com/fsnobre/genealogia-nobre.git minha-genealogia
cd minha-genealogia
```

Abra o agente de IA nessa pasta e diga *"Vamos começar."*

### O que acontece em seguida

O agente lê [`AGENTS.md`](AGENTS.md) automaticamente, confere se o repositório está desvinculado
deste modelo público e em modo privado, lê o [`GUIA.md`](GUIA.md), faz a entrevista inicial com
você (uma pergunta por vez) e monta a estrutura completa — substituindo o `AGENTS.md` de
inicialização pelas regras definitivas da sua pesquisa.

O repositório da **sua** pesquisa deve ser **privado**. Os dados da família (imagens, GEDCOM,
árvore, lotes) ficam **fora do git**, numa pasta com backup.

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
