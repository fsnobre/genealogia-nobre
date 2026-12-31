---
name: lancar-na-arvore
description: Põe, completa ou corrige pessoas, famílias, acontecimentos, lugares e fontes na árvore, por meio de um lote conferido e com cópia da versão anterior. Use sempre que algo for entrar ou mudar em minha-familia/arvore.json.
---

# Lançar na árvore

A árvore só muda por **lote**: um arquivo JSON pequeno, em `minha-familia/lotes/AAAA-MM-DD-assunto.json`. Formato completo em
`docs/FORMATO_DA_ARVORE.md`; modelo em `modelos/lote.json`.

1. **Procure antes de criar:** `arvore.py buscar "nome"` e `arvore.py mostrar I0001`. Pessoa repetida é o erro mais comum.
2. **Guarde o documento:** `arvore.py guardar minha-familia/entrada/ARQUIVO --nome 1870-05-20-batismo-ana`. O comando
   devolve o caminho para usar em `midias`.
3. **Escreva o lote.** Uma fonte por livro, coleção ou certidão; uma citação por registro, com página ou imagem, endereço,
   transcrição literal, `prova` e `confianca`. Cite em cada coisa que o documento sustenta: a pessoa, o acontecimento e a
   ligação do filho com os pais. Se a confiança for diferente para cada fato, faça mais de uma citação.
4. **Ensaie:** `arvore.py aplicar LOTE`. Leia o que vai mudar.
5. **Mostre à pessoa** em linguagem comum, com o que é certo e o que não é, e espere o «pode».
6. **Grave:** `arvore.py aplicar LOTE --gravar`. Depois `mostrar` nas pessoas tocadas, `conferir` e `pontas`.
7. Faça o «Fim de cada etapa» do `AGENTS.md`.

## Cuidados

- Corrigir pede `"motivo"` e o campo em `"trocar"`. Se a versão antiga veio de um documento, não a apague: guarde em
  `outros_nomes` ou conte a divergência na `observacao` da citação.
- Quando um documento confirma algo que veio de uma árvore, **acrescente** a citação nova e mantenha a antiga.
- Data incerta: `c. 1870`, `antes de 1870`, `depois de 1870`, `1870 a 1875`. Idade num documento dá uma faixa de 12 meses,
  não um ano exato (`datas.py idade`).
- Coordenada de lugar só com a fonte em `fonte_coordenadas`. Sem certeza de que é aquele lugar, deixe sem.
- Quem morreu e não tem data de óbito: ponha `"vivo": false`, com a fonte. Sem isso, conta como talvez vivo.
- Errou? `arvore.py desfazer`.
