# Genealogia em casa

Um kit para pesquisar a história da sua família com a ajuda do Claude. **Não é preciso saber programar.**
Você conversa em português; ele lê documentos antigos, organiza as provas, anota o que falta e monta um site
da família que abre só no seu computador.

Tudo fica numa pasta só. Funciona no Windows, no Mac e no Linux.

![O leque da família de exemplo](docs/img/leque.png)

*A família das imagens é inventada: pessoas, lugares e documentos.*

## Como começar

Você precisa de um computador, internet e uma assinatura paga do Claude.

1. **Baixe o kit.** Nesta página, clique no botão verde **Code** e depois em **Download ZIP**. Não é preciso ter
   conta no GitHub.
2. **Descompacte** numa pasta fácil de achar, como `Documentos\Genealogia`. No Windows: botão direito no arquivo,
   **Extrair tudo**.
3. **Instale o aplicativo do Claude** ([claude.com/download](https://claude.com/download)) e entre na sua conta.
4. No aplicativo, abra a aba **Code**, escolha **Local** e abra a pasta que você descompactou.
5. Escreva: **Vamos começar.**

O Claude faz algumas perguntas, prepara a pasta e traz o que você já tem, inclusive a árvore do FamilySearch.
O passo a passo com mais detalhes está em [Instalação](docs/INSTALACAO.md).

## O que dizer ao Claude

| Você quer | Diga, por exemplo |
|---|---|
| Trazer a árvore do FamilySearch | «Minha árvore está no FamilySearch. Como trago para cá?» |
| Ler um documento | «Pus uma certidão na pasta entrada. O que ela diz?» |
| Saber o que fazer agora | «Qual é a próxima pesquisa que vale mais a pena?» |
| Achar um antepassado | «Quero descobrir os pais do meu bisavô José.» |
| Conferir se algo está certo | «Que provas temos de que Ana é filha de João?» |
| Ver a árvore | «Abra o site da família.» |
| Fazer um quadro para a parede | «Quero imprimir a árvore em A2. Como faço?» |
| Desfazer | «Desfaça a última mudança.» |
| Guardar uma cópia | «Faça uma cópia de segurança.» |

## O site

Mostra a árvore em leque, em gerações e em linha do tempo, os documentos com a transcrição ao lado, um mapa dos
lugares, histórias e o que ainda falta pesquisar. Também desenha a árvore como quadro de parede, na **Tapeçaria** e no
**Pomar** (veja [Extras](docs/EXTRAS.md#imprimir-ou-mandar-para-a-família)). Para conhecê-lo, dê dois cliques em `ABRIR-EXEMPLO`
ou peça ao Claude: «Abra o site de exemplo.» Quando a sua árvore existir, use `ABRIR-ARVORE`. Na primeira vez ele precisa do
Python, um programa gratuito que o Claude ajuda a instalar.

| Pesquisa | Mapa |
|---|---|
| ![Página de pesquisa](docs/img/pesquisa.png) | ![Mapa](docs/img/mapa.png) |

## Onde ficam as suas coisas

| Pasta | O que tem |
|---|---|
| `minha-familia/` | **Tudo o que é seu**: a árvore, os documentos, as notas. Só aparece depois de começar |
| `minha-familia/entrada/` | Onde você põe arquivos para o Claude ver |
| `copias-de-seguranca/` | As cópias em ZIP |
| o resto | O kit, que você não precisa abrir |

Guarde de vez em quando uma cópia de segurança **fora do computador**, num pendrive ou na sua nuvem.

## Privacidade

- O site abre só no seu computador. Ninguém de fora vê o endereço.
- O que você pede para o Claude ler **é enviado à Anthropic**, a empresa que o faz, para ele poder responder. Se isso
  incomodar num documento de alguém vivo, não o ponha na pasta. Em Configurações, na parte de privacidade, você
  escolhe se as conversas podem ser usadas para treinar modelos.
- O Claude não põe dados de pessoas vivas em sites, e não copia CPF, RG ou passaporte para as notas.
- Esta página do GitHub é pública. Nunca envie a sua pasta `minha-familia` para cá.

## Para saber mais

- [Trazer a árvore do FamilySearch](docs/FAMILYSEARCH.md)
- [O método](GUIA.md): como se decide que algo é verdade
- [Pesquisar no Brasil](docs/PESQUISA_BRASIL.md) e [em Portugal](docs/PESQUISA_PORTUGAL.md)
- [Extras opcionais](docs/EXTRAS.md): ver no celular, Obsidian, Gramps
- [Formato da árvore](docs/FORMATO_DA_ARVORE.md), para quem programa
- [Créditos](docs/CREDITOS.md)
