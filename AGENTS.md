# AGENTS.md — Inicialização (bootstrap)

Este repositório acabou de ser criado a partir do modelo `genealogia-nobre` e ainda **não** foi
personalizado para a pesquisa do usuário.

Quando o usuário pedir para começar (ou assim que iniciar a primeira sessão aqui), siga esta
ordem:

1. **Verifique o Git e a privacidade antes de criar ou commitar qualquer coisa.**
   - Rode `git remote -v`.
   - Se `origin` ainda apontar para `fsnobre/genealogia-nobre`, avise o usuário e remova o
     remote (`git remote remove origin`). Oriente ou ajude a criar um repositório **privado**
     próprio quando ele quiser sincronizar com o GitHub.
   - Se o repositório remoto existir e for **público** ou um **fork** (forks de repositórios
     públicos no GitHub são sempre públicos), pare e oriente o usuário a criar um repositório
     **privado** independente (via *Use this template* ou repositório novo) antes de prosseguir.
2. **Leia [`GUIA.md`](GUIA.md) por inteiro.**
3. **Conduza a entrevista inicial (seção 2 do `GUIA.md`)** — uma pergunta de cada vez, sem
   despejar um formulário gigante.
4. **Execute o checklist da seção 11 do `GUIA.md`:**
   - monte a estrutura do repositório e a pasta do acervo **fora do git**;
   - copie `GUIA.md` para `docs/GUIA-INICIAL.md` (pode remover `GUIA.md` da raiz depois);
   - **substitua este `AGENTS.md` de inicialização pelo `AGENTS.md` definitivo** da pesquisa do
     usuário, adaptado às respostas da entrevista (idioma, agentes, ferramentas, caminhos e
     decisões de privacidade com data);
   - atualize o `README.md` para refletir o projeto do usuário.

## Regras invioláveis desde o primeiro minuto

- **Nunca commite** arquivos de dados familiares, imagens, PDFs, GEDCOM, bancos do Gramps, lotes
  YAML, resultados de lote, tokens, senhas ou números de documentos (CPF, RG, PIS, passaporte,
  título). O `.gitignore` já está ativo na raiz — não o contorne.
- **Nunca envie dados de pessoas possivelmente vivas** para serviços online.
- **Responda em português do Brasil**, salvo se o usuário pedir outro idioma.
