---
name: triar-livro
description: Procura uma pessoa ou um casal num livro digitalizado inteiro (batismos, casamentos, óbitos) gastando pouco e sem deixar página de fora. Use quando há uma pasta de imagens de um livro, ou antes de folhear um livro on-line sem índice.
---

# Procurar num livro inteiro

Antes: veja em `COBERTURA.md` se ele já foi lido, e em `transcricoes/` se já há texto.

1. **Uma pergunta só.** Escreva em `notas/pesquisas/` quem se procura, em que lugar e entre que anos, e de onde sai a faixa.
2. **Achar o livro.** O nome do lugar pode ter mudado (`lugar.py`). Prefira o livro cuja ficha traz as datas.
3. **Conseguir as imagens.** Em sites que não permitem coleta automática, como o FamilySearch, a pessoa baixa as páginas.
   Peça só a faixa necessária. Guarde numa subpasta de `documentos/`, com o número da imagem no nome (`m0040.jpg`).
4. **Índice primeiro.** Costuma estar no fim do volume, ou do volume seguinte.
5. **Sem índice:** leia a data de duas ou três imagens e use `achar_imagem.py` para estimar qual abrir. É estimativa: leia em
   volta, e nunca conclua «não está» só por ela.
6. **Folhas de margens:** `paginas.py margins PASTA` (o Python da `.venv`). Leia primeiro a linha de cobertura: toda imagem precisa
   aparecer. Se as tiras mostrarem só bordas ou o meio do texto, use `views`.
7. **Abra o que interessa** com `paginas.py crop IMAGEM x0 y0 x1 y1 SAÍDA --contrast` e siga a rotina `ler-documento`.
8. **Anote** em `COBERTURA.md`: livro, imagens lidas, as que faltaram, método e resultado, mesmo que nada tenha aparecido.

Pare e faça um balanço a cada 20 imagens, ou assim que o documento aparecer. Diga à pessoa o que já foi visto e se vale seguir.

## Armadilhas

- A margem costuma ter só o nome da criança, ou um número. Para achar por pais ou irmãos, é preciso ler o corpo do texto.
- Imagem que não carregou é **lacuna**, e não «não está lá».
- O batismo pode estar na paróquia da mãe ou na do irmão de idade mais próxima.
- Viu de passagem alguém com sobrenome da família? Anote uma linha na pesquisa: nome, ato, data, livro e imagem.
- Irmãos ajudam: o registro deles pode trazer os avós que faltam no seu.
