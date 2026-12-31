---
name: ler-documento
description: Lê e transcreve certidões, assentos paroquiais manuscritos, cartas e outros documentos antigos em português, com abreviaturas, letras que se confundem e graus de certeza. Use sempre que a pessoa trouxer a imagem ou o PDF de um documento da família.
---

# Ler um documento

## Ordem

1. **Pergunte de onde veio:** site, livro, página, endereço. Sem isso, ninguém o acha de novo. Procure em `transcricoes/`
   se já foi lido.
2. **Leia sem procurar.** Transcreva o que está escrito antes de comparar com a árvore. Quem espera ler «Pires» lê «Pires».
   Se você já conhece os nomes procurados, diga isso na transcrição.
3. **Conheça a letra.** Veja a página inteira e use palavras fáceis (fórmulas, meses) para aprender o alfabeto daquela mão.
   A cada troca de escrivão, recomece.
4. **Transcreva na grafia original,** sem modernizar. Abreviaturas em [abreviaturas.md](abreviaturas.md).
5. **Amplie** nomes, sobrenomes e datas duvidosos: `paginas.py crop IMAGEM x0 y0 x1 y1 SAÍDA --contrast` (ou `--irongall`
   para tinta marrom em papel amarelado). Nunca use IA que «melhora» imagem: ela inventa traços.
6. **Releia os sobrenomes letra por letra,** comparando com palavras seguras da mesma mão.
7. **Salve** em `minha-familia/transcricoes/`, pelo `modelos/transcricao.md`. Só agora compare com a árvore. Se mudar a
   leitura, mantenha a primeira e diga que traço justifica a mudança.
8. **Conte à pessoa** o que diz, em português de hoje, com as dúvidas. Depois, `lancar-na-arvore`.

Transcreva tudo o que abrir, inclusive os registros vizinhos: `integral` para a página toda, `trecho` para um recorte.

## Dúvidas

- `[?]` depois da palavra incerta; `[ilegível]`; `[rasgado]`; `[mancha]`. Duas leituras possíveis: `Miz[?] ou Piz[?]`.
- `M[ilegível]co` vale mais do que um nome inventado. Não complete porque é comum, porque o vizinho tem ou porque é o procurado.
- Dê a certeza por campo: criança, pai, mãe, data, padrinhos. Data clara não torna o sobrenome mais certo.

## O que mais confunde

- **Letras:** c/e, c/l, r/v, u/v/n, j/s, f/ſ (s longo), rr/n, Fr/Jr, M/N. **Números:** 1/7, 3/5, 5/9.
- **Grafias sem importância:** i/y/j, u/v, c/ç/s/z, h a mais, letras dobradas. `uinte` é vinte.
- **Nomes raros** viram nomes comuns na leitura apressada: Thome, Apolinario, Paschoa.
- **Meses:** `7bro` é setembro, `8bro` outubro, `9bro` novembro, `Xbro` dezembro.
- **Quem é quem:** «mulher de» depois de um nome feminino apresenta o marido dela, não o pai da criança.
- **Mais de uma data:** nascimento, batismo em casa, santos óleos, registro. Separe.
- **Entrelinhas e margens:** «natural» riscado e «legitimado» por cima podem trazer o casamento dos pais.
- **Ano apagado:** se o texto cita o dia da semana, `datas.py semana` desempata.

## Certidões brasileiras

- Veja quem **declarou**. Pai que declara nascimento é informante primário; vizinho que declara óbito, não.
- Data do registro não é data do nascimento. Registro feito anos depois erra mais.
- Leia as **averbações** na margem: casamento, óbito, mudança de nome.
- `matricula.py` diz o cartório, o livro e a folha. Não copie número de documento nem matrícula de pessoa viva.
