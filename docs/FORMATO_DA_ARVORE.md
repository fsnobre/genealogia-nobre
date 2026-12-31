# Formato da árvore

Para agentes e para quem programa. Quem só usa o kit não precisa ler.

`minha-familia/arvore.json` é um JSON em UTF-8. Só `arvore.py` grava nele: confere tudo, guarda a versão anterior em `copias/`
(as 50 últimas) e troca o arquivo de uma vez.

```json
{"formato": 1, "titulo": "Família de …", "raizes": ["I0001"],
 "pessoas": {}, "familias": {}, "eventos": {}, "lugares": {}, "fontes": {}, "citacoes": {}, "midias": {}}
```

Cada seção liga um identificador a um objeto: `I` pessoa, `F` família, `E` evento, `P` lugar, `S` fonte, `C` citação, `O` mídia,
seguidos de quatro a seis algarismos. `raizes` diz de quem o leque parte. Campo fora da lista abaixo é erro.

| Seção | Campos |
|---|---|
| `pessoas` | `nome`, `sobrenome`, `sexo` (`M`, `F`, `?`), `vivo` (`true`/`false`, só quando se sabe), `outros_nomes` (lista de objetos com `nome`, `sobrenome` e `citacoes`), `familysearch` (código da pessoa lá), `notas` (lista de textos), `citacoes` |
| `familias` | `pai`, `mae`, `filhos` (`{"I0001": {"citacoes": ["C0001"]}}`), `citacoes`, `notas` |
| `eventos` | `tipo`, `data`, `lugar`, `descricao`, `pessoas` (`{"I0001": "principal"}`; outros papéis: padrinho, testemunha…) **ou** `familia`, `citacoes` |
| `lugares` | `nome` («Cidade, Estado, País»), `lat`, `long`, `fonte_coordenadas` |
| `fontes` | `titulo`, `autor`, `publicacao`, `url` |
| `citacoes` | `fonte`, `referencia` (livro, folha, imagem), `data` (do registro), `confianca` (0 a 4), `prova`, `transcricao`, `observacao`, `url`, `midias` |
| `midias` | `arquivo` (relativo a `minha-familia/`), `descricao` |

**Prova:** `{"fonte": …, "informante": …, "evidencia": …}`

- `fonte`: `original` (o registro ou a imagem dele), `derivada` (certidão, índice, transcrição), `autoral` (livro, relato de
  alguém), `arvore` (árvore de outra pessoa);
- `informante`: `primario` (participou ou viu), `secundario` (soube por outros), `desconhecido`;
- `evidencia`: `direta` (diz o fato), `indireta` (pede raciocínio), `negativa` (falta onde deveria estar).

A conferência recusa confiança acima de 1 para `arvore`, e acima de 2 para `autoral` e para evidência `indireta` ou `negativa`.
A escala está no `AGENTS.md`.

**Datas:** `12/05/1870`, `05/1870`, `1870`, `c. 1870`, `antes de 1870`, `depois de 1870`, `1870 a 1875`; no fim, se couber,
`(estimada)` ou `(calculada)`. O que não seguir esses modelos fica como texto, sem ordem no tempo.

**Tipos de evento:** Nascimento, Batismo, Casamento, Proclamas, Noivado, Divórcio, Óbito, Sepultamento, Cremação, Residência,
Ocupação, Educação, Formatura, Serviço militar, Emigração, Imigração, Naturalização, Censo, Propriedade, Testamento, Inventário.
Outros são aceitos, com aviso.

## Lotes

Um lote tem as mesmas seções. Modelo: `modelos/lote.json`.

- **Criar:** use um apelido com `+` como chave (`"+avo"`) e em todo lugar que aponte para ele. O programa dá o número.
- **Completar:** use a chave que já existe. Campo vazio é preenchido; listas somam sem repetir.
- **Trocar** um valor já preenchido: `"trocar": ["eventos.E0003.data"], "motivo": "leitura corrigida na imagem"`.
- **Remover:** `"remover": ["I0009"], "motivo": "…"`. A conferência acusa se algo ainda apontar para o removido.
- `titulo` e `raizes` também podem vir no lote.

```
python ferramentas/arvore.py aplicar lote.json            # ensaio: mostra o que mudaria
python ferramentas/arvore.py aplicar lote.json --gravar
python ferramentas/arvore.py desfazer
```

## Notas que o site mostra

Textos em `minha-familia/notas/`, com um cabeçalho entre linhas `---`. Os modelos estão em `modelos/`. Com
`estado: rascunho`, o site avisa que o texto ainda não foi aprovado; quando a pessoa aprovar, troque para `estado: revisado`.

## GEDCOM

`importar` lê GEDCOM 5.5, 5.5.1 e 7, em UTF-8 ou UTF-16, e guarda tudo com confiança até 1. Na codificação antiga ANSEL os
acentos saem errados, e ele avisa: exporte de novo em UTF-8. `exportar` escreve 5.5.1 e deixa
de fora quem talvez esteja vivo. Imagens e notas não são exportadas.
