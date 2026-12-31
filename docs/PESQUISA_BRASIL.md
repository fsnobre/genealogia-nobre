# Pesquisar no Brasil

Leia só a parte de que precisar. Endereços e regras mudam: confira antes de planejar em cima deles. Parte das táticas vem do
[`genealogia-brasil`](https://github.com/jotage0410/genealogia-brasil) (MIT) e nem todas foram testadas por nós.

## 1. Certidões civis

O registro civil vale no país todo desde 1889; antes disso, procure a Igreja.

- Peça sempre **inteiro teor**, e não o breve relato: traz declarante, testemunhas, avós e averbações.
- **Onde:** no próprio cartório ou em [registrocivil.org.br](https://registrocivil.org.br). Muitos livros estão no FamilySearch.
- **Quem pode pedir** (Provimento CNJ 149/2023, arts. 113 a 119): óbito, qualquer pessoa, sem dizer o motivo. Nascimento e
  casamento em inteiro teor pedem requerimento assinado, com motivo e parentesco; descendente em linha reta pede o de
  falecido sem ordem judicial.
- **Matrícula de 32 números:** `matricula.py` diz o cartório, o livro, a folha e o termo.
- **Ordem que rende mais:** óbito (é livre e costuma citar pais, cônjuge e filhos), casamento (pais dos noivos), nascimento (avós).
- **Habilitação de casamento:** o processo guarda os papéis que os noivos entregaram. Se a certidão cita os documentos do art. 180
  do Código de 1916, sobretudo o n.º 3 (licença dos pais) ou o n.º 5 (óbito do cônjuge anterior), peça cópia do processo.
- **Registro tardio:** muita gente foi registrada anos depois de nascer. Diferença de até uns cinco anos entre documentos não
  prova que são pessoas diferentes. Vale mais o papel mais próximo do fato.

## 2. O lugar mudou de nome ou de dono

Procurar um registro antigo pelo município de hoje dá zero falso.

1. `python ferramentas/lugar.py "Lugar, UF" --ano 1890` mostra o município da época. Confira a aba **História** do
   [IBGE Cidades](https://cidades.ibge.gov.br). Muitos nomes mudaram em 1943.
2. Inventários e processos ficam na **sede da comarca** da época.
3. Livros da Igreja seguem a paróquia e a diocese da época.
4. Cartório extinto passou os livros a outro: veja [Justiça Aberta](https://www.cnj.jus.br/corregedoriacnj/justica-aberta/) e a
   [Transparência do Registro Civil](https://transparencia.registrocivil.org.br/cartorios).

## 3. Igreja

- Batismo, casamento e óbito, muitos no FamilySearch; o resto, na cúria ou na paróquia. Escreva com nome, datas e lugar.
- **Processo de casamento religioso:** costuma trazer o batismo dos noivos. As dispensas de parentesco dizem os avós comuns:
  `parentesco.py` interpreta os graus.
- **Legitimação:** «natural» riscado e «legitimado» por cima, com a data do casamento dos pais na margem.
- **Muitos nomes no mesmo dia com um só padrinho** costuma ser crisma, e não batismo.
- **Batismo que não aparece:** tente a paróquia em que foi batizado o irmão de idade mais próxima.

## 4. FamilySearch

Quem pesquisa é a pessoa, no site. Oriente com estas táticas:

- **Sobrenome errado no índice:** dentro do filme da paróquia, busque pelo primeiro nome do pai ou da mãe, com `*` no sobrenome.
- **Coleção do estado errado:** se deu zero, repita sem lugar nem coleção.
- **Livro sem índice:** há muito mais imagens do que nomes indexados. Procure o lugar no **Catálogo** e folheie.
- **São Paulo:** os formulários de óbito do registro civil trazem naturalidade e pais, e incluem quem morava em outro estado.

## 5. Jornais e diários oficiais

- **[Hemeroteca Digital](https://memoria.bn.gov.br/hdb/uf.aspx):** comece pelo estado e por todos os períodos, com o nome entre aspas. Para
  separar homônimos, acrescente a cidade fora das aspas.
- Procure editais de casamento pelo nome do pai: revelam irmãos. Boletins eleitorais listam exclusões por óbito.
- «Faleceu ontem» conta da data da carta, não da capa do jornal.
- O computador lê mal jornal velho: tente com e sem acento, só a parte menos comum do nome e outras grafias (`grafias.py`).
  Nome partido no fim da linha some. Abra sempre a imagem: ele também junta o fim de uma coluna com o começo da outra.
- Muitos estados têm hemerotecas próprias, com jornais que a Biblioteca Nacional não tem.

## 6. Óbitos recentes

- [CNF Brasil](https://falecidosnobrasil.org.br): óbitos desde 2000, com cobertura diferente por município. Pesquisa a pessoa, da
  página inicial, com dois nomes ou mais: com uma palavra só, ele busca apenas pelo começo do nome. Confira se a ficha é da
  busca que acabou de fazer.
- Cemitérios e funerárias municipais costumam responder por e-mail ou telefone.

## 7. Terras, eleitores, imigrantes, justiça

- **Censo de 1920:** há volumes no [Internet Archive](https://archive.org) com donos de terras por município. Leia os vizinhos na mesma
  página: parentes aparecem juntos.
- **Registros paroquiais de terras** (1854 a 1860), nos arquivos públicos estaduais.
- **Estrangeiros:** Arquivo Nacional (sistema SIAN), com entradas, naturalizações e fichas consulares; Arquivo Público do Estado de São
  Paulo, com Hospedaria, listas de bordo e registros de estrangeiros, que trazem pai e mãe.
- **Inventários e testamentos:** arquivo do tribunal ou do estado. Muitos não aparecem em busca on-line: escreva ao arquivo.
- **Listas de moradores** (fim do século XVIII e século XIX), sobretudo em São Paulo e Minas.
- Diretório de links: [Colégio Brasileiro de Genealogia](https://cbg.org.br/links-uteis).

## 8. Antepassados escravizados e indígenas

- Batismos e óbitos podem estar em livros separados. O nome do senhor costuma ser a chave: procure inventários, matrículas de 1872,
  cartas de alforria e escrituras de compra e venda.
- O sobrenome pode ter sido adotado na liberdade. Siga a pessoa por padrinhos, lugar e família.
- Para famílias indígenas, procure registros de aldeamentos e missões. A tradição oral vale como pista, com quem contou e quando.
- Trate com respeito, inclusive o que os documentos dizem com palavras ofensivas: transcreva fielmente e explique fora da transcrição.

## Antes de escrever «não achei»

Busque na mesma coleção, com os mesmos filtros, alguém que com certeza está lá. Se nem essa pessoa aparece, o problema é a busca:
anote `não pesquisável`. Escreva o alcance: «zero para tal nome em tal coleção, de tal a tal ano», e nunca «não existe».
