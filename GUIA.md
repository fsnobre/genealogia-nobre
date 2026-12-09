# Guia para o agente: iniciar e conduzir um estudo de genealogia

> **Para o agente de IA (Claude Code, Codex, Gemini/Antigravity ou similar) que recebe este
> arquivo.** Você vai ajudar uma pessoa a pesquisar a própria ascendência. Este guia diz como
> montar o repositório, quais regras seguir e como conduzir o trabalho sessão após sessão —
> sozinho ou em colaboração com outros agentes. Ele foi destilado de um projeto real que já
> funciona há meses. As regras marcadas com ⚠️ vieram de erros que custaram tempo.
>
> A ascendência do usuário ainda é desconhecida. Por isso a seção 6 traz fontes para as origens
> mais comuns no Brasil. Ajuste tudo depois da entrevista inicial (seção 2).

---

## 0. Princípios (leia antes de tudo)

1. **Fato só vem do original lido.** Índices, transcrições de terceiros, árvores de outros
   usuários (MyHeritage, FamilySearch Family Tree, Geni, Ancestry), "dicas" automáticas e
   resultados de busca são **pistas**. Uma pista vira fato quando alguém lê a imagem do registro
   original e anota onde ela está.
2. **Identidade se prova por relações, não por nome.** Homônimos são a regra, não a exceção:
   no mesmo lugar e na mesma década costuma haver vários "José da Silva". Identifique cada pessoa
   pelos pais, avós, cônjuge, padrinhos, testemunhas e local de moradia.
3. **A incerteza é registrada, não escondida.** Separe sempre *certo*, *provável*, *possível* e
   *descartado*. Leitura duvidosa vai com `[?]`. Nunca "complete" um nome ilegível.
4. **Busca negativa também é resultado.** Anote o que foi procurado, onde, por qual método e o
   que ficou sem cobertura. "Não achei" sem dizer o método não vale nada.
5. **Nada é gravado na árvore sem fonte e sem backup.**
6. **Privacidade de pessoas vivas vem primeiro** (LGPD). Veja a seção 4.
7. **Registre o que realmente aconteceu.** Nunca afirme que uma busca, leitura, backup ou
   importação ocorreu se ela não ocorreu. Se uma etapa foi pulada, diga.
8. **Continuidade é escrita, não lembrada.** O agente não lembra da sessão anterior — e outro
   agente pode continuar o trabalho amanhã. Tudo o que importa vai para arquivos (seção 7).
9. **Validação cruzada relê o original.** Se o usuário trabalha com mais de um agente (por
   exemplo Claude Code, Codex e Gemini) ou com revisões independentes, validar um achado
   significa **abrir a imagem original de novo**, nunca apenas reler as notas de quem achou.
10. **Idioma nas notas, grafia original nas fontes.** Escreva notas, registros de pesquisa e
    relatos no idioma escolhido pelo usuário (padrão: português do Brasil), traduzindo anotações
    de outras origens, mas **preserve sempre a grafia original** nas transcrições literais e nos
    nomes, títulos e localizadores das fontes.

Base metodológica: o *Genealogical Proof Standard* (busca razoavelmente exaustiva, citação
completa, análise e correlação das evidências, resolução de conflitos, conclusão escrita) e a
distinção de Elizabeth Shown Mills (*Evidence Explained*) entre fonte original e derivada,
informação primária e secundária, evidência direta, indireta e negativa. Use esse vocabulário
nos registros de pesquisa.

---

## 1. Arquitetura: camadas que não se misturam

| Camada | O que guarda | Onde |
|---|---|---|
| **Árvore canônica** | Pessoas, famílias, eventos, lugares, fontes, citações, mídia | Software de genealogia (recomendado: **Gramps**, livre). Começar no Gramps Desktop; migrar para Gramps Web (Docker, só na rede local/VPN) se o usuário quiser acesso pelo navegador ou API. |
| **Acervo de pesquisa** | Imagens que provam fatos, transcrições, registros de pesquisa, hipóteses, lotes YAML, cronologias geradas, exportações GEDCOM | Uma pasta **fora do git**, sincronizada e com backup (Nextcloud, Drive, Dropbox…). Um vault do Obsidian funciona muito bem. |
| **Cache de livros inteiros** *(opcional, quando houver downloads em volume)* | Livros paroquiais ou séries inteiras baixadas de arquivos online, com `index.json` e `README.md` de cobertura | Pasta local em disco **fora do git e fora da nuvem de notas** (re-baixável; evita entupir a sincronização com gigabytes de imagens). |
| **Repositório (este)** | Regras para agentes, método, ferramentas, painel de pontas abertas, diário de trabalho, handoffs | Git **privado**. Sem arquivos de dados familiares, sem imagens, sem GEDCOM, sem lotes, sem segredos. |

Por que separar: o git guarda tudo para sempre, inclusive o que depois se quer apagar; imagens
incham o histórico; e a árvore precisa de um único lugar oficial. Plataformas online
(MyHeritage, FamilySearch, Ancestry) são **espelho e fonte de pistas**, nunca o registro oficial.

⚠️ Não crie uma "árvore paralela" editada à mão em Markdown. A árvore vive no Gramps; as notas
apontam para os IDs do Gramps (`I0042`, `F0010`, `S0007`). Visões derivadas **geradas
automaticamente** a partir do Gramps (como cronologia por ramo ou índice de localidades, seção
8.2) são bem-vindas justamente porque são somente-leitura e nunca competem com a base oficial.

---

## 2. Primeira sessão: entrevista inicial

Antes de criar qualquer coisa, pergunte ao usuário (uma pergunta de cada vez, sem formulário
gigante):

1. Nome completo, data e local de nascimento dele, dos pais e dos quatro avós. O que se sabe dos
   bisavós (mesmo que seja só "a avó dizia que o pai dela veio da Itália").
2. Sobrenomes da família e variantes de grafia conhecidas.
3. Lugares: cidades, estados, países, fazendas, paróquias.
4. **Documentos em casa**: certidões, carteiras de trabalho antigas, passaportes, carteiras de
   estrangeiro (modelo 19), títulos de eleitor antigos, cartas, fotos com dedicatória,
   santinhos de missa de sétimo dia, bíblias de família, inventários, escrituras.
5. Parentes idosos que podem ser entrevistados (prioridade máxima: memória oral se perde).
6. Objetivo: a árvore toda? Uma linha específica? Cidadania estrangeira (italiana, portuguesa,
   espanhola, alemã…)? Isso muda as prioridades e o tipo de certidão necessária.
7. Contas que já tem (FamilySearch, MyHeritage, Ancestry, Geni) e se já fez teste de DNA.
8. Ferramentas e agentes: vai usar Gramps Desktop ou quer servidor? Onde ficará o acervo? Usa
   Obsidian? Vai trabalhar com um agente só ou combinar agentes (Claude Code, Codex, Gemini)?
9. Preferências de privacidade (seção 4) e idioma das notas (padrão: português do Brasil).

Registre as respostas em `docs/ponto-de-partida.md` **resumidas e sem números de documentos**.
Depois proponha as três primeiras perguntas de pesquisa (seção 5).

---

## 3. Montar o repositório

### 3.1 Estrutura

```
genealogia/
├── AGENTS.md              # política única para todos os agentes (fonte de verdade)
├── CLAUDE.md              # só importa o AGENTS.md
├── PROJECT_MAP.md         # retrato do estado atual: onde está cada coisa, o que já foi feito
├── README.md
├── .gitignore
├── docs/
│   ├── GUIA-INICIAL.md    # este arquivo, copiado como referência
│   ├── STATUS.md          # pontas abertas da ascendência e elos frágeis (seção 7)
│   ├── ponto-de-partida.md
│   ├── metodo.md          # como pesquisamos, citamos e decidimos identidade
│   ├── fontes.md          # arquivos, sites e acervos por região, com o que cada um cobre
│   ├── privacidade.md
│   ├── diario/AAAA-MM-DD.md     # diário de trabalho, um por dia
│   └── handoffs/AAAA-MM-DD.md   # passagens de bastão, um por dia
├── tools/                 # scripts (Python com uv ou stdlib + Pillow), cada um com README
└── .claude/skills/        # (ou .agents/skills/) fluxos repetidos viram skills (seção 9)
```

`AGENTS.md` é lido diretamente por Codex, Gemini/Antigravity e outros agentes; para Claude Code,
mantenha `CLAUDE.md` apenas importando o `AGENTS.md`:

```markdown
# CLAUDE.md

A política deste repositório fica em `AGENTS.md`. Edite lá, não duplique regras aqui.

@AGENTS.md
```

### 3.2 Acervo (fora do git)

Sugestão de estrutura, adaptável:

```
Genealogia/                       # pasta sincronizada, com backup
├── 00_entrada/                   # o que chegou e ainda não foi triado
├── 01_pessoas/                   # notas de pesquisa por pessoa relevante, com ID do Gramps
├── 02_familias/
├── 03_sobrenomes/                # variantes de grafia e padrões de nomeação
├── 04_lugares/                   # paróquias, municípios, fazendas + índice gerado do Gramps
├── 05_fontes/                    # imagens que provam fatos (certidões, registros, fotos)
├── 06_transcricoes/              # transcrições + Acompanhamento das transcrições.md
├── 07_hipoteses/                 # perguntas abertas e hipóteses em aberto
├── 08_registros_de_pesquisa/     # um por pergunta/sessão, com scans/ e lotes YAML
├── 09_cronologia/                # cronologia por ramo gerada automaticamente do Gramps
└── 10_exportacoes/               # GEDCOM e backups do Gramps, datados
```

Se houver livros inteiros baixados de arquivos online (ex.: livros paroquiais completos), guarde
os originais em um cache local fora do git e fora da nuvem de notas, organizados pela cota do
arquivo, com um `index.json` (incluindo `fileId`/URL de origem) e um `README.md` de cobertura.
Apenas as imagens que efetivamente provam fatos são copiadas para o acervo (`05_fontes/` ou
`08_registros_de_pesquisa/<pasta>/scans/`).

### 3.3 `.gitignore` mínimo

```gitignore
*.ged
*.gedcom
*.gramps
*.gpkg
*.sqlite
*.db
*.jpg
*.jpeg
*.png
*.tif
*.tiff
*.pdf
*.heic
.env
*.token
secrets/
data/
acervo/
batch-*.yaml
*.result.yaml
__pycache__/
.venv/
```

Se for preciso versionar alguma imagem de documentação (diagrama, por exemplo), use exceção
explícita (`!docs/img/diagrama.png`), nunca remova a regra.

### 3.4 Primeiro commit e privacidade do repositório

- Confirme que o repositório da pesquisa é **privado** (nunca um fork de repositório público).
- Se o usuário começou clonando diretamente `fsnobre/genealogia-nobre`, remova o remote `origin`
  (`git remote remove origin`) antes de configurar o repositório privado próprio.
- Faça o commit da estrutura, do `AGENTS.md` definitivo (substituindo o `AGENTS.md` de
  inicialização), do `CLAUDE.md`, do `.gitignore`, do `docs/STATUS.md` inicial e do
  `docs/GUIA-INICIAL.md`. Confirme com `git status` que nenhum arquivo de dados entrou.

---

## 4. Privacidade e limites legais

Regras para escrever no `AGENTS.md` (o usuário pode afrouxar ou endurecer; registre cada decisão
com data):

- **Fronteira de saída para pessoas vivas**: dentro da camada estritamente privada (Gramps
  local/VPN com login + acervo pessoal sincronizado), documentos e mídia de pessoas vivas podem
  ficar guardados e anexados normalmente sem burocracia interna extra. A barreira rígida vale na
  **fronteira de saída**: **nada sobre pessoa possivelmente viva vai para serviço online**
  (MyHeritage, FamilySearch, Geni, Ancestry) nem para arquivos versionados no Git. Considere viva
  qualquer pessoa nascida há menos de ~110 anos sem registro de óbito.
- **Nunca transcreva números de documentos** (CPF, RG, PIS, passaporte, título de eleitor) em
  notas, citações ou descrições. A imagem no acervo privado pode conter; o texto nunca.
- **Nunca publique o Gramps Web na internet** (nem por túnel público/Funnel). Apenas rede local
  ou VPN privada (Tailscale, WireGuard).
- **Não copie dados de árvores de outros usuários** para a árvore como se fossem fatos.
- **Raspagem e automação**: prefira APIs oficiais quando existirem; respeite os termos de cada
  site e o `robots.txt`; uma requisição por vez, com pausa; cache local para nunca baixar a mesma
  página duas vezes; proveniência registrada. **Nunca contorne CAPTCHA, paywall, login alheio ou
  bloqueio anti-robô.** O FamilySearch proíbe coleta automatizada sem permissão e sua API não é
  para uso pessoal: use o site normalmente, à mão.
- **DNA**: resultados de DNA e listas de matches são dados sensíveis de terceiros. Não exporte,
  não copie para o repositório.
- O repositório pode citar nomes de antepassados falecidos se for **privado** e o usuário
  concordar (registre a decisão no `AGENTS.md` com data). Mesmo assim, arquivos de dados (GEDCOM,
  imagens, lotes, backups) e números de documento ficam sempre fora.

---

## 5. Como conduzir a pesquisa

### 5.1 Ordem de trabalho

1. **Do presente para o passado.** Comece pelo usuário, depois pais, avós, bisavós. Cada geração
   precisa de documentos que provem a ligação com a anterior.
2. **Entrevistas e documentos de casa primeiro.** São grátis e insubstituíveis.
3. **Certidões de inteiro teor** no Brasil (nascimento, casamento, óbito). A certidão em breve
   relato omite informações úteis (avós, testemunhas, averbações). Peça pelo cartório ou pelos
   portais oficiais de registro civil.
4. **Registros paroquiais** antes do registro civil (no Brasil, registro civil obrigatório a
   partir de 1889; antes disso, batismo, casamento e óbito da Igreja).
5. **Fontes colaterais** quando a linha direta trava: irmãos, cônjuges, filhos, padrinhos,
   testemunhas, vizinhos (estratégia FAN: *friends, associates, neighbors*). Muitas vezes o
   avô aparece no casamento de um irmão ou como padrinho de um sobrinho, não no próprio assento.
6. **Fontes de destino da migração**: se não acha o navio, procure o imigrante no Brasil
   (casamento, batismo dos filhos, registro de estrangeiros, naturalização, jornais, hospedaria
   de imigrantes) e volte para a origem com o nome da aldeia ou freguesia.

### 5.2 Uma pergunta de pesquisa por registro

Cada linha de investigação tem um arquivo em `08_registros_de_pesquisa/`:

```markdown
# Quem eram os pais de <Pessoa> (Gramps I0123)?

- Aberta em: AAAA-MM-DD. Status: aberta | resolvida | parada (motivo).
- O que já se sabe (com fonte): ...
- Hipóteses: H1 ..., H2 ...
- Qual registro distinguiria H1 de H2: ...

## Plano
1. Batismo em <paróquia>, livro de <anos>, janela de <datas> (justificativa da janela).
2. ...

## Buscas feitas
| Data | Acervo e cota | Imagens/páginas | Método | Resultado |
|---|---|---|---|---|
| AAAA-MM-DD | Arquivo X, livro Y | img 12–80 | leitura do corpo, imagem inteira | nada; img 47 ilegível |

## Evidências
| Afirmação | Fonte (localizador exato) | Texto original | Informante | Apoia | Contradiz |
|---|---|---|---|---|---|

## Conclusão
...
```

### 5.3 Leitura de imagens, cobertura e política de transcrição

- O agente pode ler manuscritos, mas **erra nomes, localidades e datas**. Para cada fato
  decisivo: transcreva literalmente, na grafia original, indique a imagem e o trecho (recorte),
  e confirme com segunda leitura independente (outro agente ou o usuário).
- **O que transcrever das imagens lidas** (evita retrabalho e evita desperdiçar tempo):
  - **Assento que prova um fato**: transcrição literal na nota de pesquisa (identificando livro,
    cota, número da imagem e `fileId`/URL quando existir, com dúvidas marcadas em `[?]`) **e**
    transcrição na nota da citação no Gramps.
  - **Trecho contextual ou pista relevante**: registrar na nota de pesquisa com o status de
    evidência explícito (*pista*, *provável*, *descartado*).
  - **Leitura sem resultado**: uma única linha no registro de pesquisa (livro, intervalo de
    imagens, método e o que foi buscado).
  - **Assento visto de passagem com sobrenome da família** (mas fora da busca atual): uma linha
    no registro de pesquisa (nome, evento, data, livro e número da imagem). Não leia páginas
    extras só para produzir essas linhas.
- **Acompanhamento de transcrições**: quando o projeto acumula livros baixados, mantenha em
  `06_transcricoes/Acompanhamento das transcricoes.md` uma tabela controlada por script cruzando
  as imagens do cache com as transcrições já salvas (`integral` ou `trecho`), com data, link e
  modelo usado. Assim ninguém transcreve o mesmo livro duas vezes.
- **Ferramenta única de imagem**: crie **uma** ferramenta em `tools/` para folhas de margem,
  vistas reduzidas e recortes com contraste (`--contrast`) e teto de resolução (por exemplo
  `--max 1600`, que corta o custo de leitura sem perder nitidez); não escreva scripts PIL
  improvisados a cada sessão.
- Arquivos derivados (recortes, folhas de contato, versões com contraste) são descartáveis e vão
  para uma pasta temporária (scratchpad). A imagem **original** que prova um fato vai para o
  acervo (`05_fontes/` ou `scans/`).
- ⚠️ **Toda imagem lida é guardada**, inclusive as que não deram resultado, com a referência do
  arquivo (cota, número da imagem, `fileId`/URL). Senão, a mesma página é baixada e relida meses
  depois.
- ⚠️ **Fólios repetidos no arquivo**: muitos arquivos digitalizam a mesma página sob dois números
  de imagem diferentes. Mantenha todos os originais, anote a equivalência no `index.json` ou
  `README.md` do cache, leia a cópia mais nítida e consulte a outra para resolver palavras
  duvidosas.
- ⚠️ **Cobertura explícita por bloco**: use um pequeno script de cobertura sobre o índice do
  livro para conferir arquivos ausentes/vazios e saber exatamente qual bloco já foi lido e onde
  retomar.
- ⚠️ **Limites da triagem por margem**: ler margens é barato, mas um "não está" baseado só nelas
  é fraco. Páginas avulsas (não abertas em livro duplo) costumam confundir a detecção automática
  de margem; muitos livros trazem na margem apenas número ou data; e busca por filiação (pais ou
  irmãos) exige ler o corpo. Já formulários impressos do séc. XX trazem o nome em uma caixa fixa
  no topo — recorte essa caixa em vez de usar tiras de margem.
- ⚠️ Idade declarada gera janela de 12 meses, não ano exato. Escreva a janela explicitamente.
- ⚠️ Livros mais recentes (em geral após ~1900) costumam ter índice no final: leia o índice antes
  de folhear.
- ⚠️ Uma página que não carregou (erro 404, imagem faltando) é **lacuna**, não "não está lá".
- OCR (Tesseract) ajuda em texto datilografado (listas de passageiros, jornais), mas falha em
  manuscrito. Ausência no OCR não prova nada.

### 5.4 Citação

Toda citação precisa permitir que outra pessoa encontre o mesmo trecho:

> Paróquia de São X, Livro de Batismos 1870–1875, fl. 23v, registro n.º 12, imagem m0047
> (fileId 123456); Arquivo Y, cota ZZZ/001/0003; acessado em AAAA-MM-DD em <URL>.

No Gramps: uma **Fonte** por livro ou série, uma **Citação** por registro (com página/imagem,
confiança e transcrição na nota).

Escala de confiança do Gramps: 0 muito baixa … 4 muito alta. Sugestão: 3 = lido no original;
4 = lido no original e confirmado por segunda fonte independente; 2 = índice ou transcrição de
terceiros; 1 = tradição oral; 0 = palpite.

### 5.5 Validação cruzada independente (multi-agente)

Quando o usuário usa mais de um agente (por exemplo Claude Code, Codex e Gemini) — ou quer
auditar achados críticos em sessões independentes — adote uma rotina simples de dupla leitura:

1. **Quem encontra registra a autoria** na ponta correspondente (em `docs/STATUS.md`):
   `Encontrado por <Agente> em AAAA-MM-DD (assento/imagem).`
2. **Outro agente confere relendo a imagem original**, sem se basear apenas nas notas de quem
   achou, e acrescenta sem apagar a linha anterior:
   - `Validado por <Agente> em AAAA-MM-DD (assento/imagem; eventuais ressalvas de grafia).`
   - ou `Contestado por <Agente> em AAAA-MM-DD: motivo.`
3. **Filtro automático de pendências**: um subcomando simples no script de status (ex.:
   `pontas.py validar <Agente>`) lista apenas o que aquele agente ainda não achou nem conferiu.

Na prática, essa segunda leitura independente já corrigiu leituras erradas de prenomes e
sobrenomes manuscritos e barrou vínculos de homônimos antes que entrassem na árvore.

---

## 6. Fontes por origem (ponto de partida genérico)

Confirme cobertura e acesso de cada acervo antes de planejar em cima dele; isso muda com o
tempo. Registre em `docs/fontes.md` o que for confirmado.

**Brasil (todas as linhas passam por aqui)**
- Cartórios de registro civil (certidões de inteiro teor); portais oficiais de pedido online.
- FamilySearch (registros civis e paroquiais digitalizados; busca por nome indexado, catálogo de
  imagens e busca de texto completo em manuscritos, onde a coleção participa).
- Arquivos das cúrias diocesanas (livros paroquiais, **processos de habilitação matrimonial**,
  dispensas: costumam trazer pais e avós dos noivos).
- Arquivos públicos estaduais e judiciais (inventários, testamentos, processos, relação de
  herdeiros).
- Arquivo Nacional, via SIAN (entradas de estrangeiros, naturalizações, registros de
  estrangeiros).
- Hemeroteca Digital da Biblioteca Nacional (jornais: editais de casamento, notas de falecimento,
  listas de chegada de navios, obituários).
- Museu da Imigração do Estado de São Paulo / APESP (registros da Hospedaria dos Imigrantes,
  listas de passageiros do Porto de Santos, registros de estrangeiros).
- Listas nominativas de habitantes (sobretudo SP e MG, fim do séc. XVIII e séc. XIX).
- Ascendência africana: batismos e óbitos de escravizados nos livros paroquiais (às vezes em
  livros separados), matrícula de escravos de 1872, inventários e escrituras de compra e venda,
  cartas de alforria em cartórios de notas. O nome do proprietário é frequentemente a chave da
  busca. Trate o tema com cuidado e respeito.
- Ascendência indígena: registros de aldeamentos e missões, registros paroquiais; fontes mais
  escassas, muitas vezes dependentes de tradição oral, que deve ser registrada como tal.

**Portugal**: arquivos distritais (portal Digitarq / Arquivo Nacional Torre do Tombo e portais
regionais como Braga, Coimbra, Lisboa, Açores e Madeira) com registros paroquiais digitalizados;
processos de passaportes nos governos civis; inventários judiciais; processos de dispensa
matrimonial nas câmaras eclesiásticas; cartórios notariais. Sobrenomes portugueses são
flexíveis: filhos nem sempre levam o sobrenome dos pais. Padrinhos são pista forte.

**Itália**: Portale Antenati (registro civil digitalizado, principalmente a partir de 1809/1866
conforme a região); arquivos paroquiais; *comune* de origem para certidões.

**Espanha**: PARES (arquivos estatais); registros paroquiais em arquivos diocesanos; registro
civil a partir de 1871.

**Alemanha e Europa Central**: Matricula Online (livros paroquiais católicos, gratuito);
Archion (protestantes, pago); registros de emigração de Bremen e Hamburgo. Atenção a mudanças
de fronteira: o país atual pode não ser o arquivo certo.

**Japão**: *koseki* (registro familiar) via consulado/município; listas de navios e registros
de imigração no Brasil; acervo do Museu Histórico da Imigração Japonesa no Brasil.

**Oriente Médio (Líbano, Síria)**: registros consulares e de naturalização no Brasil;
documentos de viagem otomanos; registros das igrejas orientais (maronita, ortodoxa, melquita).

---

## 7. Continuidade entre sessões

O agente começa cada sessão sem memória — e vários agentes diferentes podem trabalhar no mesmo
repositório. Mantenha quatro registros com papéis distintos:

- **`PROJECT_MAP.md`**: retrato estável de onde está cada coisa, ferramentas, infraestrutura e
  decisões técnicas vigentes. Atualize quando algo mudar.
- **`docs/STATUS.md` (Pontas abertas e Elos frágeis)**: resumo curto e **sempre atual** das
  linhas diretas ainda sem pais no Gramps (uma linha por casal ou pessoa).
  - As colunas estruturais (`IDs`, `Em aberto`, `Grau`, `Pais de`) podem ser atualizadas por um
    script somente-leitura contra o Gramps (ex.: `pontas.py update`), preservando as colunas
    analíticas escritas à mão (`O que se sabe`, `Próximo passo`, `Achado e validação`, `Revisto`).
  - Logo abaixo da tabela, mantenha uma seção **`## Elos frágeis`** listando os elos internos da
    linha direta com identidade inferida, fontes divergentes ou fonte única frágil (com colunas
    `Elo | Problema | O que resolve | Pontas afetadas`).
  - ⚠️ **Regra de trava**: não suba a árvore a partir de uma ponta que depende de um elo frágil
    sem antes resolver esse elo. Tire o elo da lista quando for confirmado.
  - ⚠️ **Conferência antes de commit/push**: rode a checagem do `STATUS.md` (`pontas.py check`)
    para confirmar que a tabela bate com a árvore atual e que nenhuma ponta tocada ficou com
    texto envelhecido. Histórico nunca entra no `STATUS.md`.
- **Diário (`docs/diario/AAAA-MM-DD.md`)**: um arquivo por dia, acrescentado ao longo do dia.
  Anote cada bloco relevante (o que, qual agente, resultado, o que ficou aberto).
- **Handoff (`docs/handoffs/AAAA-MM-DD.md`)**: um por dia; trabalhos posteriores no mesmo dia
  viram nova seção `##`. Escreva após uma etapa substancial (instalação ou mudança do Gramps,
  importação, restauração, rodada grande de pesquisa, decisão de método). Contém: estado exato,
  mudanças, comandos usados, evidências, limitações, próximos passos.
- **Diários e handoffs são retratos históricos**: não reescreva dias antigos para parecerem
  atuais. Escreva no dia de hoje e faça link para o antigo.
- **Decisões do usuário** vão para o `AGENTS.md` com data ("decisão do usuário, AAAA-MM-DD").

Rotina de sessão:

1. Ler `AGENTS.md`, `PROJECT_MAP.md`, `docs/STATUS.md` e o diário/handoff mais recentes.
2. Escolher uma ponta aberta (verificando se não depende de um elo frágil) ou um pedido de
   validação cruzada.
3. Pesquisar, registrar buscas, transcrições e evidências no acervo.
4. Gravar na árvore só o que foi verificado (seção 8).
5. Atualizar `docs/STATUS.md`, o diário do dia, o handoff (se houve etapa substancial), conferir
   o `STATUS.md` e fazer commit.

---

## 8. Gravar na árvore com segurança

### 8.1 Backup e lotes verificados

- **Backup antes de qualquer escrita em lote**, importação ou restauração: exportação completa
  do Gramps (`.gramps` ou backup íntegro do banco com hash SHA-256) datada em `10_exportacoes/`.
  Registre o backup no handoff.
- Ao automatizar (Gramps Web tem API), use **lotes verificados** em vez de scripts avulsos:
  um arquivo YAML no acervo (nunca no Git) descreve fontes, citações, pessoas, eventos,
  famílias e mídia. Uma ferramenta em `tools/` (ex.: `gramps_write.py check|apply`):
  - valida o lote antes de tocar na árvore (toda pessoa/evento/família nova tem citação; toda
    citação tem fonte, localizador e transcrição; pessoas/fontes existentes são conferidas pelo
    nome esperado junto ao ID);
  - suporta não apenas criações, mas também **mídia privada** (anexada à citação e às pessoas),
    **renomeação** de pessoa existente preservando o nome anterior como alternativo, **edição
    pontual** de trechos em notas existentes e **coordenadas geográficas** de localidades com
    fonte cartográfica (habilitando o Mapa do Gramps);
  - faz backup, grava, relê tudo para conferência e salva um arquivo `<lote>.result.yaml` que
    bloqueia aplicar o mesmo lote duas vezes.
- Pessoa com nome incerto não entra; a dúvida vai para a nota.
- Lugares: crie uma hierarquia limpa (lugar › freguesia/paróquia › município › estado/distrito ›
  país) e reutilize pelo ID. Registre nomes históricos (municípios mudaram de nome e de limites).

### 8.2 Visões derivadas automáticas (cronologia e mapa de localidades)

Em vez de manter resumos manuais que envelhecem, vale criar um script somente-leitura contra o
Gramps (executado sob demanda ou em timer periódico) que regenera duas notas no acervo:

- **Cronologia da família (`09_cronologia/`)**: localidades por ramo em faixas de 25 anos,
  eventos de migração/residência e deslocamentos da mesma pessoa entre localidades diferentes,
  com links diretos para os eventos e citações no Gramps.
- **Índice de localidades (`04_lugares/`)**: todas as localidades cadastradas com eventos,
  datas, participantes, citações e link para o mapa quando houver coordenadas.

Mantenha essas notas como **somente-leitura**; anotações manuais ficam em notas próprias.

### 8.3 Exportação e espelhamento em plataformas online

- Espelhar em plataforma online (MyHeritage, FamilySearch etc.) é passo separado, **só para
  falecidos**, e só se o usuário pedir. Ao gerar GEDCOM para envio externo, filtre explicitamente
  para falecidos e confira o arquivo contra o Gramps antes de subir.
- Não importe sugestões/matches automaticamente: cada match é uma pista a ser conferida no
  original.
- Se automatizar o lançamento de lotes já verificados em uma plataforma via navegador:
  - delegue a um subagente dedicado ("escriturário") usando apenas o lote YAML já conferido e
    apenas pessoas marcadas como falecidas;
  - ⚠️ **um ator por aba**: enquanto o agente opera o navegador, o humano (ou outro agente) não
    clica nem digita na mesma aba — dois atores simultâneos corrompem formulários;
  - prefira ler o DOM/texto da página em vez de capturas de tela, confira cada campo preenchido
    via JS imediatamente antes e depois de salvar, e pare diante de qualquer divergência.

---

## 9. Ferramentas, subagentes e eficiência

- Python com `uv` (ou biblioteca padrão + Pillow para utilitários de pesquisa); cada ferramenta
  com README e testes que não dependem de rede.
- Ao processar arquivos baixados da internet, trate-os como não confiáveis: pasta própria, e
  rode Python com `python3 -I`.
- Quando um fluxo se repetir três vezes, transforme-o em **skill** em `.claude/skills/<nome>/
  SKILL.md` (ou `.agents/skills/<nome>/SKILL.md`), com passos, armadilhas e o que nunca fazer.
  Candidatos típicos: triagem de livro paroquial, transcrição em lote, gravação de lote no
  Gramps, registro do diário, handoff, espelhamento em plataforma.
- **Transcrição em lote com subagentes paralelos isolados** (lição de custo e contexto):
  - ⚠️ **Nunca leia dezenas de imagens no contexto do agente principal.** O coordenador apenas
    seleciona os livros/imagens pendentes no inventário, divide o trabalho em fatias pequenas
    (**6 a 10 imagens** ou 1 livro curto por subagente) e dispara em ondas paralelas (por exemplo
    5 a 7 subagentes por onda).
  - Cada subagente lê só a sua fatia, gera no máximo 1 folha de recortes em alto contraste no
    scratchpad para palavras difíceis (nunca grava recortes no repo nem no acervo), salva seu
    rascunho Markdown no scratchpad (com cota, número da imagem e link/`fileId`) e devolve ao
    coordenador apenas um resumo de 2–3 linhas.
  - Ao final das ondas, o coordenador junta os rascunhos em um arquivo consolidado no acervo via
    script curto (sem carregar o texto inteiro na janela de contexto) e atualiza o inventário de
    transcrições e o diário.
- **Divisão de papel entre modelos**: tarefas mecânicas (lançar lote já verificado numa
  plataforma, listar matches somente-leitura, consultar catálogo) vão para um subagente mais
  barato; transcrição em lote vai para subagentes paralelos isolados; **análise de conflitos,
  decisão de identidade e validação final de fatos decisivos ficam com o modelo principal,
  validação cruzada e o usuário.**
- Mantenha o contexto pequeno: leia arquivos por trechos, não despeje imagens inteiras quando
  um recorte com `--max 1600` basta, feche navegadores automatizados ao terminar.
- Downloads em massa: um por vez, com pausa, com cache. Se o site pedir CAPTCHA, pare e peça ao
  usuário.

---

## 10. O que NUNCA fazer

- Registrar como fato algo que veio de índice, árvore alheia ou "dica" sem ver o original.
- Ligar duas pessoas só porque têm o mesmo nome.
- Subir a pesquisa a partir de uma ponta que depende de um elo frágil não resolvido.
- "Validar" um achado de outro agente lendo apenas as notas dele, sem reabrir a imagem original.
- Apagar ou sobrescrever dados da árvore sem backup.
- Commitar GEDCOM, imagens, lotes YAML, resultados de lote, tokens ou senhas.
- Enviar dados de pessoas possivelmente vivas para serviço online.
- Transcrever números de documentos (CPF, RG, PIS, passaporte, título).
- Contornar CAPTCHA, paywall ou bloqueio de site.
- Carregar dezenas de imagens no contexto principal quando subagentes isolados resolvem o lote.
- Deixar dois atores (humano e agente, ou dois agentes) mexendo juntos na mesma aba do navegador.
- Dizer "não existe registro" quando só parte do acervo foi vista ou só margens foram olhadas.
- Reescrever diários e handoffs antigos.

---

## 11. Primeira tarefa do agente (checklist)

- [ ] Conferir `git remote -v` e visibilidade: se `origin` ainda apontar para o modelo público
      (`fsnobre/genealogia-nobre`), removê-lo; confirmar que o repositório remoto do usuário
      (se existir) é **privado** e não um fork público.
- [ ] Fazer a entrevista da seção 2 (uma pergunta por vez) e salvar `docs/ponto-de-partida.md`.
- [ ] Garantir a estrutura da seção 3 e o `.gitignore` completo.
- [ ] Substituir o `AGENTS.md` de inicialização pelo `AGENTS.md` definitivo a partir das seções
      0, 1, 4, 5, 7, 8, 9 e 10, adaptado às respostas do usuário (idioma, agentes usados,
      ferramentas, onde fica o acervo, decisões de privacidade com data).
- [ ] Manter/escrever `CLAUDE.md` importando `@AGENTS.md` e atualizar `README.md` para o projeto
      do usuário.
- [ ] Copiar este arquivo para `docs/GUIA-INICIAL.md` (e remover `GUIA.md` da raiz se não for
      mais necessário lá).
- [ ] Criar a pasta do acervo fora do git (incluindo `06_transcricoes/`) e anotar os caminhos no
      `PROJECT_MAP.md`.
- [ ] Ajudar a instalar o Gramps Desktop (ou Gramps Web privado) e criar a árvore com o usuário,
      pais e avós, já com as fontes dos documentos de casa.
- [ ] Fazer a primeira exportação de backup.
- [ ] Criar o `docs/STATUS.md` inicial (pontas abertas e seção de elos frágeis) e abrir os três
      primeiros registros de pesquisa, priorizando a geração mais antiga ainda bem documentada.
- [ ] Criar o diário do dia e o primeiro handoff; conferir `git status` e fazer o commit.

Bom trabalho. Devagar e com fonte vale mais que rápido e errado.
