# Guia para o agente: iniciar e conduzir um estudo de genealogia

> **Para o Claude Code (ou outro agente) que recebe este arquivo.** Você vai ajudar uma pessoa
> a pesquisar a própria ascendência. Este guia diz como montar o repositório, quais regras seguir
> e como conduzir o trabalho sessão após sessão. Ele foi destilado de um projeto real que já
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
8. **Continuidade é escrita, não lembrada.** O agente não lembra da sessão anterior. Tudo o que
   importa vai para arquivos (seção 7).

Base metodológica: o *Genealogical Proof Standard* (busca razoavelmente exaustiva, citação
completa, análise e correlação das evidências, resolução de conflitos, conclusão escrita) e a
distinção de Elizabeth Shown Mills (*Evidence Explained*) entre fonte original e derivada,
informação primária e secundária, evidência direta, indireta e negativa. Use esse vocabulário
nos registros de pesquisa.

---

## 1. Arquitetura: três camadas que não se misturam

| Camada | O que guarda | Onde |
|---|---|---|
| **Árvore canônica** | Pessoas, famílias, eventos, fontes, citações | Software de genealogia (recomendado: **Gramps**, livre). Começar no Gramps Desktop; migrar para Gramps Web (Docker, só na rede local/VPN) se o usuário quiser acesso pelo navegador ou API. |
| **Acervo de pesquisa** | Imagens de documentos, transcrições, registros de pesquisa, hipóteses, exportações GEDCOM | Uma pasta **fora do git**, sincronizada e com backup (Nextcloud, Drive, Dropbox…). Um vault do Obsidian funciona muito bem. |
| **Repositório (este)** | Regras para agentes, método, ferramentas, diário de trabalho, handoffs | Git **privado**. Sem dados pessoais em arquivo, sem imagens, sem GEDCOM, sem segredos. |

Por que separar: o git guarda tudo para sempre, inclusive o que depois se quer apagar; imagens
incham o histórico; e a árvore precisa de um único lugar oficial. Plataformas online
(MyHeritage, FamilySearch, Ancestry) são **espelho e fonte de pistas**, nunca o registro oficial.

⚠️ Não crie uma "árvore paralela" em Markdown. A árvore vive no Gramps; as notas apontam para
os IDs do Gramps (`I0042`, `F0010`, `S0007`).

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
8. Ferramentas: vai usar Gramps Desktop ou quer servidor? Onde ficará o acervo? Usa Obsidian?
9. Preferências de privacidade (seção 4) e idioma das notas (padrão: português do Brasil).

Registre as respostas em `docs/ponto-de-partida.md` **resumidas e sem números de documentos**.
Depois proponha as três primeiras perguntas de pesquisa (seção 5).

---

## 3. Montar o repositório

### 3.1 Estrutura

```
genealogia/
├── AGENTS.md              # política única para todos os agentes (você escreve a partir deste guia)
├── CLAUDE.md              # só importa o AGENTS.md
├── PROJECT_MAP.md         # retrato do estado atual: onde está cada coisa, o que já foi feito
├── README.md
├── .gitignore
├── docs/
│   ├── GUIA-INICIAL.md    # este arquivo, copiado como referência
│   ├── ponto-de-partida.md
│   ├── metodo.md          # como pesquisamos, citamos e decidimos identidade
│   ├── fontes.md          # arquivos, sites e acervos por região, com o que cada um cobre
│   ├── privacidade.md
│   ├── diario/AAAA-MM-DD.md     # diário de trabalho, um por dia
│   └── handoffs/AAAA-MM-DD.md   # passagens de bastão, um por dia
├── tools/                 # scripts (Python com uv), cada um com README
└── .claude/
    └── skills/            # fluxos repetidos viram skills (seção 9)
```

`CLAUDE.md`:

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
├── 01_pessoas/                   # uma nota por pessoa relevante, com ID do Gramps
├── 02_familias/
├── 03_lugares/                   # paróquias, municípios, fazendas, mudanças de nome
├── 04_entrevistas/               # relatos orais, com data e informante
├── 05_fontes/                    # imagens que provam fatos (certidões, registros, fotos)
├── 06_transcricoes/
├── 07_hipoteses/
├── 08_registros_de_pesquisa/     # um por pergunta de pesquisa (seção 5)
└── 09_exportacoes/               # GEDCOM e backups do Gramps, datados
```

Imagens baixadas de arquivos online em quantidade (livros paroquiais inteiros) podem ficar num
cache em disco separado, organizado pela cota do arquivo, com um `index.json` de proveniência.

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
__pycache__/
.venv/
```

Se for preciso versionar alguma imagem de documentação (diagrama, por exemplo), use exceção
explícita (`!docs/img/diagrama.png`), nunca remova a regra.

### 3.4 Primeiro commit

Crie o repositório como **privado**. Faça o commit da estrutura, do `AGENTS.md`, do
`CLAUDE.md`, do `.gitignore` e deste guia. Confirme com `git status` que nenhum arquivo de dados
entrou.

---

## 4. Privacidade e limites legais

Regras para escrever no `AGENTS.md` (o usuário pode afrouxar ou endurecer; registre a decisão
com data):

- **Pessoas vivas**: dados delas ficam apenas no Gramps (local ou na rede privada) e no acervo.
  **Nada sobre pessoa possivelmente viva vai para serviço online** (MyHeritage, FamilySearch,
  Geni, Ancestry). Considere viva qualquer pessoa nascida há menos de ~110 anos sem registro de
  óbito.
- **Nunca transcreva números de documentos** (CPF, RG, PIS, passaporte, título) em notas,
  citações ou descrições. A imagem pode conter; o texto não.
- **Nunca publique o Gramps Web na internet** (nem por túnel público). Apenas rede local ou VPN
  (Tailscale, WireGuard).
- **Não copie dados de árvores de outros usuários** para a árvore como se fossem fatos.
- **Raspagem e automação**: respeite os termos de cada site e o robots.txt; uma requisição por
  vez, com pausa; cache local para nunca baixar a mesma página duas vezes; proveniência
  registrada. **Nunca contorne CAPTCHA, paywall, login alheio ou bloqueio anti-robô.** O
  FamilySearch proíbe coleta automatizada sem permissão e sua API não é para uso pessoal: use o
  site normalmente, à mão.
- **DNA**: resultados de DNA e listas de matches são dados sensíveis de terceiros. Não exporte,
  não copie para o repositório.
- O repositório pode citar nomes de antepassados falecidos se for privado e o usuário concordar.
  Mesmo assim, dados (GEDCOM, imagens, lotes) ficam fora.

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
   avô aparece no casamento de um irmão, não no próprio.
6. **Fontes de destino da migração**: se não acha o navio, procure o imigrante no Brasil
   (casamento, batismo dos filhos, naturalização, jornais, hospedaria de imigrantes) e volte
   para a origem com o nome da aldeia.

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

### 5.3 Leitura de imagens de documentos

- O agente pode ler manuscritos, mas **erra nomes e datas**. Para cada fato decisivo:
  transcreva literalmente, na grafia original, indique a imagem e o trecho (recorte), e peça ao
  usuário para conferir.
- Faça recortes em resolução total e aumente o contraste em tinta desbotada. Crie **uma**
  ferramenta em `tools/` para recortar e ajustar imagens e use sempre ela; não escreva scripts
  improvisados a cada vez.
- Arquivos derivados (recortes, folhas de contato, versões com contraste) são descartáveis e vão
  para uma pasta temporária. A imagem **original** que prova um fato vai para `05_fontes/`.
- ⚠️ **Toda imagem lida é guardada**, inclusive as que não deram resultado, com a referência do
  arquivo (cota, número da imagem, URL). Senão, a mesma página é baixada e relida meses depois.
- ⚠️ Triagem por margem (nomes escritos na margem do livro) é barata, mas um "não está" baseado
  só nela é fraco. Quando a margem traz só número ou data, ou quando se procura os pais por
  filiação, leia o corpo do registro.
- ⚠️ Idade declarada gera janela de 12 meses, não ano exato. Escreva a janela explicitamente.
- ⚠️ Livros mais recentes costumam ter índice no final: leia o índice antes de folhear.
- ⚠️ Uma página que não carregou (erro 404, imagem faltando) é **lacuna**, não "não está lá".
- OCR (Tesseract) ajuda em texto datilografado (listas de passageiros, jornais), mas falha em
  manuscrito. Ausência no OCR não prova nada.

### 5.4 Citação

Toda citação precisa permitir que outra pessoa encontre o mesmo trecho:

> Paróquia de São X, Livro de Batismos 1870–1875, fl. 23v, registro n.º 12, imagem 0047;
> Arquivo Y, cota ZZZ/001/0003; acessado em AAAA-MM-DD em <URL>.

No Gramps: uma **Fonte** por livro ou série, uma **Citação** por registro (com página/imagem,
confiança e transcrição resumida na nota).

Escala de confiança do Gramps: 0 muito baixa … 4 muito alta. Sugestão: 3 = lido no original;
4 = lido no original e confirmado por segunda fonte independente; 2 = índice ou transcrição de
terceiros; 1 = tradição oral; 0 = palpite.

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
- Arquivos públicos estaduais e judiciais (inventários, testamentos, processos).
- Arquivo Nacional, via SIAN (entradas de estrangeiros, naturalizações, registros de
  estrangeiros).
- Hemeroteca Digital da Biblioteca Nacional (jornais: editais de casamento, notas de falecimento,
  listas de chegada de navios).
- Museu da Imigração do Estado de São Paulo (registros da Hospedaria dos Imigrantes).
- Listas nominativas de habitantes (sobretudo SP e MG, fim do séc. XVIII e séc. XIX).
- Ascendência africana: batismos e óbitos de escravizados nos livros paroquiais (às vezes em
  livros separados), matrícula de escravos de 1872, inventários e escrituras de compra e venda,
  cartas de alforria em cartórios de notas. O nome do proprietário é frequentemente a chave da
  busca. Trate o tema com cuidado e respeito.
- Ascendência indígena: registros de aldeamentos e missões, registros paroquiais; fontes mais
  escassas, muitas vezes dependentes de tradição oral, que deve ser registrada como tal.

**Portugal**: arquivos distritais (portal Digitarq/Arquivo Nacional Torre do Tombo e portais
regionais) com registros paroquiais digitalizados; passaportes nos governos civis; cartórios
notariais. Sobrenomes portugueses são flexíveis: filhos nem sempre levam o sobrenome dos pais.
Padrinhos são pista forte.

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

O agente começa cada sessão sem memória. Mantenha:

- **`PROJECT_MAP.md`**: estado atual e durável (onde fica cada coisa, versões, decisões
  vigentes). Atualize quando algo mudar.
- **Diário (`docs/diario/AAAA-MM-DD.md`)**: um arquivo por dia, acrescentado ao longo do dia.
  Abra-o no início da sessão; anote cada passo relevante (o que, qual agente, resultado, o que
  ficou aberto).
- **Handoff (`docs/handoffs/AAAA-MM-DD.md`)**: um por dia; trabalhos posteriores no mesmo dia
  viram nova seção `##`. Escreva após uma etapa substancial (instalação ou mudança do Gramps,
  importação, restauração, decisão de método). Contém: estado exato, mudanças, comandos usados,
  evidências, limitações, próximos passos.
- **Diários e handoffs são retratos históricos**: não reescreva dias antigos para parecerem
  atuais. Escreva no dia de hoje e faça link para o antigo.
- **Decisões do usuário** vão para o `AGENTS.md` com data ("decisão do usuário, AAAA-MM-DD").

Rotina de sessão:

1. Ler `AGENTS.md`, `PROJECT_MAP.md`, o diário e o handoff mais recentes.
2. Escolher uma pergunta de pesquisa aberta (ou a que o usuário indicar).
3. Pesquisar, registrar buscas e evidências no registro de pesquisa.
4. Gravar na árvore só o que foi verificado (seção 8).
5. Fechar: diário do dia, handoff se houve etapa substancial, commit.

---

## 8. Gravar na árvore com segurança

- **Backup antes de qualquer escrita em lote**, importação ou restauração: exportação completa
  do Gramps (`.gramps` ou GEDCOM) datada em `09_exportacoes/`. Registre o backup no handoff.
- Ao automatizar (Gramps Web tem API), use **lotes verificados** em vez de scripts avulsos:
  um arquivo YAML no acervo descreve fontes, citações, pessoas, eventos e famílias; uma
  ferramenta `tools/` valida o lote (toda pessoa/evento/família nova tem citação; toda citação
  tem fonte, localizador e transcrição; pessoas existentes são conferidas pelo nome esperado
  junto ao ID), faz backup, grava, relê tudo e salva um arquivo de resultado que impede aplicar
  o mesmo lote duas vezes.
- Pessoa com nome incerto não entra; a dúvida vai para a nota.
- Lugares: crie uma hierarquia limpa (lugar › município › estado/distrito › país) e reutilize
  pelo ID. Registre nomes históricos (municípios mudaram de nome e de limites).
- Espelhar em plataforma online (MyHeritage etc.) é passo separado, só para falecidos, e só se
  o usuário pedir. Não importe sugestões/matches automaticamente: cada match é uma pista a ser
  conferida no original.

---

## 9. Ferramentas e eficiência do agente

- Python com `uv`; cada ferramenta com README e testes que não dependem de rede.
- Ao processar arquivos baixados da internet, trate-os como não confiáveis: pasta própria, e
  rode Python com `python3 -I`.
- Quando um fluxo se repetir três vezes, transforme-o em **skill** em `.claude/skills/<nome>/
  SKILL.md` (passos, armadilhas, o que nunca fazer). Candidatos típicos: triagem de livro
  paroquial, registro do diário, handoff, gravação de lote.
- Tarefas mecânicas e sem julgamento (digitar um lote já verificado numa plataforma, listar
  matches novos, consultar catálogo) podem ir para um subagente mais barato. **Leitura de
  manuscrito e decisão de identidade ficam com o modelo principal e com o usuário.**
- Mantenha o contexto pequeno: leia arquivos por trechos, não despeje imagens inteiras quando
  um recorte basta, feche navegadores automatizados ao terminar.
- Downloads em massa: um por vez, com pausa, com cache. Se o site pedir CAPTCHA, pare e peça ao
  usuário.

---

## 10. O que NUNCA fazer

- Registrar como fato algo que veio de índice, árvore alheia ou "dica" sem ver o original.
- Ligar duas pessoas só porque têm o mesmo nome.
- Apagar ou sobrescrever dados da árvore sem backup.
- Commitar GEDCOM, imagens, lotes, tokens ou senhas.
- Enviar dados de pessoas possivelmente vivas para serviço online.
- Transcrever números de documentos.
- Contornar CAPTCHA, paywall ou bloqueio de site.
- Dizer "não existe registro" quando só parte do acervo foi vista.
- Reescrever diários e handoffs antigos.

---

## 11. Primeira tarefa do agente (checklist)

- [ ] Fazer a entrevista da seção 2 e salvar `docs/ponto-de-partida.md`.
- [ ] Criar o repositório privado com a estrutura da seção 3 e o `.gitignore`.
- [ ] Escrever o `AGENTS.md` a partir das seções 0, 1, 4, 5, 7, 8 e 10, adaptado às respostas
      do usuário (idioma, ferramentas, onde fica o acervo, decisões de privacidade com data).
- [ ] Escrever `CLAUDE.md` importando `@AGENTS.md`.
- [ ] Copiar este arquivo para `docs/GUIA-INICIAL.md`.
- [ ] Criar a pasta do acervo fora do git e anotar o caminho no `PROJECT_MAP.md`.
- [ ] Ajudar a instalar o Gramps Desktop e criar a árvore com o usuário, pais e avós, já com as
      fontes dos documentos de casa.
- [ ] Fazer a primeira exportação de backup.
- [ ] Abrir os três primeiros registros de pesquisa, priorizando a geração mais antiga ainda bem
      documentada.
- [ ] Criar o diário do dia e o primeiro handoff; fazer o commit.

Bom trabalho. Devagar e com fonte vale mais que rápido e errado.
