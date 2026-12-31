---
name: revisar-conclusao
description: Escreve e põe à prova uma conclusão que depende de raciocínio, com leitura às cegas dos documentos decisivos. Use quando a ligação entre pais e filhos é indireta, quando há homônimos possíveis ou quando as fontes divergem, antes de lançar como fato.
---

# Revisar uma conclusão

Um registro direto, legível e sem conflito dispensa isto.

## 1. Escrever

Use `modelos/conclusao.md` em `minha-familia/notas/conclusoes/`. Liste os documentos a favor **e** contra, os homônimos
possíveis e o que ainda não foi lido.

## 2. Ler às cegas

Quem revisa não pode saber o que se espera encontrar.

1. Copie as imagens decisivas sem nome nem metadados: `copia_cega.py PASTA_TEMPORARIA IMAGENS --key MAPA.json`, com o mapa
   fora da pasta.
2. Peça licença à pessoa para usar um revisor separado (um subagente novo, sem o histórico da conversa). Entregue só as
   cópias e peça: transcrição literal, que ato é, quem são as pessoas, que parentescos o texto **declara** e o que ele omite.
   Não conte nomes, datas nem a hipótese.
3. Salve essa leitura. Ela não muda mais.

Sem revisor separado, peça à pessoa que leia os nomes decisivos na imagem antes de você dizer o que leu. Reler sozinho o que
você mesmo já leu não é revisão independente: diga isso na nota.

## 3. Contestar

Agora com a conclusão à mostra:

- Cada nome e data citados batem com a leitura às cegas?
- O que prova que a pessoa de um documento é a mesma do outro? Que homônimos cabem?
- O parentesco está escrito ou foi deduzido?
- Qual é a melhor explicação rival, e que documento separaria as duas?
- Cópias e índices do mesmo registro foram contados como provas diferentes?
- A certeza declarada combina com o que sobrou?

Não achar problema é um resultado válido. Não invente um.

## 4. Fechar

1. Confira na imagem todo problema que mude o resultado. Quem revisa também erra.
2. Se as leituras divergem num ponto decisivo, mostre o recorte ampliado à pessoa. Não se decide por maioria.
3. Anote na conclusão o veredito (`sustenta-se`, `sustenta-se com correções`, `não se sustenta`), quem revisou e a data.
4. Lance na árvore com a confiança que restou, aponte a conclusão na `observacao` da citação e atualize «Elos frágeis».
