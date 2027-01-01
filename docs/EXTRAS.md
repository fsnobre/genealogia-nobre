# Extras opcionais

**Nada disto é necessário.** O kit funciona inteiro sem servidor, sem nuvem e sem outros programas. Peça ajuda ao Claude
para qualquer item.

## Ver o site no celular, de qualquer lugar (Tailscale)

O [Tailscale](https://tailscale.com) liga os seus aparelhos numa rede só sua, sem abrir nada para a internet. O computador
precisa estar ligado, com o site aberto.

1. Instale o Tailscale no computador e no celular, com a mesma conta.
2. Descubra o nome do computador na rede, parecido com `meu-pc.nome-da-rede.ts.net`.
3. Abra o site dizendo esse nome: `python abrir.py --nome meu-pc.nome-da-rede.ts.net`
4. Em outra janela do terminal: `tailscale serve 8765`. Na primeira vez, ele pode pedir para ativar o HTTPS.
5. No celular, abra o endereço `https://` que apareceu.

Para parar: `tailscale serve reset`. **Nunca use `tailscale funnel`**: ele publica o site na internet, com os dados de
pessoas vivas.

## Imprimir ou mandar para a família

A página **Imprimir** do site gera folhas que podem ser salvas em PDF. Confira se há pessoas vivas antes de mandar.

Para um quadro de parede, há duas páginas no menu **Mais**, do tamanho A3 até 3 × 2 m:

- **Tapeçaria:** os antepassados de uma pessoa, com cara de tapeçaria antiga. Fruto dourado quer dizer que a linha continua
  acima.
- **Pomar:** cada pessoa é um fruto, com uma cor por ramo. Mostra os antepassados de uma pessoa ou os descendentes de um
  casal, até 8 gerações. Ponto amarelo: a linha continua. Borda tracejada: a pessoa já aparece em outro galho.

O desenho leva de alguns segundos a cerca de um minuto, conforme o número de pessoas. **Imprimir ou salvar PDF** já usa o
papel escolhido; **Baixar SVG** gera um arquivo que não perde qualidade ao ser ampliado. Quem talvez esteja vivo
aparece só com o primeiro nome, a não ser que você escolha «nome e datas». Mesmo assim, releia o desenho antes de mandar.

## Ler as notas no Obsidian

As notas são textos simples em `minha-familia/notas/`. No [Obsidian](https://obsidian.md), escolha «Abrir pasta como cofre»
e aponte para `minha-familia`.

## Guardar em nuvem (OneDrive, Google Drive, Nextcloud)

O mais seguro é copiar os ZIPs de `copias-de-seguranca/`. Se preferir a pasta inteira na nuvem, não trabalhe em dois
computadores ao mesmo tempo, porque um pode apagar o que o outro fez.

## Usar em outros programas (Gramps, RootsMagic, MyHeritage)

Peça: «Exporte a árvore em GEDCOM.» Quem talvez esteja vivo fica de fora, e o nome dessas pessoas é trocado por
«[pessoa viva]» nos títulos e descrições. A troca só reconhece nome com sobrenome: releia o arquivo antes de publicá-lo.
Imagens e notas não vão junto. Para uso próprio, no seu computador, existe a versão com todos.

Quem quiser várias pessoas editando a mesma árvore pode conhecer o [Gramps Web](https://www.grampsweb.org), que pede um
servidor.

## Histórico com Git

Para quem já usa: a pasta `minha-familia/` está no `.gitignore` de propósito. Se quiser guardá-la em Git, crie outro
repositório, **privado**, só para ela. Um fork deste é sempre público.
