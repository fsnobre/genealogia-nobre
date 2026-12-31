# O método

Como se decide, neste kit, que algo sobre a família é verdade. Serve para a pessoa que pesquisa e para o agente que ajuda.
Nasceu de uma pesquisa real, feita por meses com agentes de IA. Os itens com ⚠️ vieram de erros que custaram tempo.

As regras curtas que o agente segue estão no [`AGENTS.md`](AGENTS.md).

## 1. Pista e prova

Quase tudo o que se acha na internet é **pista**: a árvore de outra pessoa, o resumo digitado de um registro, uma dica automática. Uma
pista vira **prova** quando alguém lê a imagem do documento e anota onde ela está.

⚠️ Dez árvores iguais não valem mais do que uma. Elas se copiam, com os erros junto.

Para cada documento, três perguntas:

1. **É o original ou uma cópia?** O livro do padre vale mais do que o índice feito a partir dele.
2. **Quem informou estava lá?** A mãe sabe quando o filho nasceu; o genro que declarou o óbito talvez não saiba o nome da sogra do morto.
3. **O documento diz isso, ou nós deduzimos?** «Filho de João» é direto. «Mora com João e tem o mesmo sobrenome» é indireto.

Daí sai a **confiança**, de 0 a 4. No começo quase tudo é 1, e isso é normal: a pesquisa consiste em subir esse número.

## 2. Nome igual não é a mesma pessoa

⚠️ No mesmo lugar e na mesma década costuma haver vários «José da Silva». Reconheça alguém pelo conjunto: pais, cônjuge, avós, padrinhos,
lugar, idade, ofício.

Quando houver homônimos, faça uma tabela com todos os registros do nome, inclusive padrinhos e testemunhas. Os mesmos padrinhos voltando em
batismos de irmãos são indício forte, mas ainda indício.

⚠️ **Irmãos:** «Ana é filha de João» e «Ana é irmã de Tomé» não provam que João é pai de Tomé.

## 3. A ordem do trabalho

1. **Do presente para o passado,** uma geração por vez. Pular uma geração costuma levar à família errada.
2. **Casa primeiro:** certidões na gaveta, fotos com escrita no verso, santinhos de missa, cartas, e a conversa com os mais velhos.
   Anote quem contou e quando.
3. **Certidões de inteiro teor.** O óbito é o mais fácil de pedir e cita muita gente.
4. **Livros da Igreja,** antes do registro civil.
5. **Quando trava, vá para os lados:** irmãos, cunhados, padrinhos, vizinhos. O avô que falta no seu documento pode estar no do irmão.

Uma pergunta por vez, escrita: «Quem eram os pais de José, nascido em tal lugar por volta de 1880?» Antes de buscar, liste onde a resposta
**poderia** estar. A pergunta só está bem pesquisada quando cada item da lista foi lido ou tem anotado por que não foi.

## 4. Ler documentos antigos

O Claude lê manuscritos, mas **erra nomes e datas**. Por isso:

- transcreve primeiro, com a grafia do original, e só depois compara com a árvore. ⚠️ Quem sabe o que procura acaba lendo o que procura;
- marca a dúvida: `[?]`, `[ilegível]`. Um nome pela metade vale mais do que um inventado;
- guarda a transcrição de tudo o que abriu, para não ler duas vezes;
- mostra a você o recorte ampliado quando um nome decisivo está difícil. Você conhece os nomes da família, e isso ajuda, desde que você
  leia **antes** de ele dizer o que leu.

⚠️ A idade num documento dá uma faixa de 12 meses, não um ano. E as pessoas arredondavam.

## 5. Não achar também é resultado

Anote o que foi procurado, onde, com que grafias e em que páginas. Isso evita repetir a busca daqui a três meses.

⚠️ Antes de escrever «zero», procure no mesmo lugar algo que com certeza existe. Se também não aparecer, a busca é que falhou.

⚠️ Imagem que não abriu é lacuna. Não quer dizer «não está lá».

## 6. Pontas abertas e elos frágeis

- **Ponta aberta:** alguém da linha direta sem pais conhecidos. É onde a árvore pode crescer.
- **Elo frágil:** uma ligação que está na árvore, mas com prova fraca ou deduzida. É onde ela pode estar errada.

⚠️ Resolver um elo frágil vale mais do que achar uma geração nova acima dele. Se ele cair, tudo o que está acima cai junto. A página
**Pesquisa** do site põe em ordem o que mais vale a pena.

## 7. Concluir por escrito

Quando nenhum documento diz a ligação com todas as letras, escreva o raciocínio: as provas a favor, as contra, os homônimos afastados e o
que faria você mudar de ideia. Depois, alguém que não participou relê as imagens decisivas sem saber a resposta esperada. Só então vai para a
árvore.

É o que pede o *Genealogical Proof Standard*, padrão usado por genealogistas profissionais: busca ampla, citações completas, análise, conflitos
resolvidos e conclusão escrita.

Quando duas fontes divergem, ficam as duas: a que prevaleceu, a vencida e o motivo.

## 8. Citar bem

Outra pessoa precisa conseguir achar o mesmo trecho:

> Paróquia de São X, batismos 1870–1875, folha 23 verso, registro 12, imagem 47; Arquivo Y; endereço; visto em 12/01/2026.

O endereço sozinho não basta, porque sites mudam.

## 9. Pessoas vivas e assuntos delicados

- Quem nasceu há menos de 110 anos e não tem morte registrada conta como vivo. Nada sobre essa pessoa sai do seu computador para sites.
- Números de documentos não vão para as notas.
- Famílias têm segredos. Antes de pôr no site um pai desconhecido, uma prisão ou uma adoção, pense em quem vai ler. A nota pode ficar como
  rascunho.
- Teste de DNA pode ajudar, mas traz dados de parentes que não pediram para aparecer.

## 10. Por onde a família veio

Comece sempre pelo Brasil: o documento brasileiro costuma dizer o lugar de origem, sem o qual não se acha nada do outro lado. Confira a
cobertura de cada acervo antes de contar com ele.

- **Brasil:** [`docs/PESQUISA_BRASIL.md`](docs/PESQUISA_BRASIL.md), com fontes para antepassados escravizados e indígenas.
- **Portugal:** [`docs/PESQUISA_PORTUGAL.md`](docs/PESQUISA_PORTUGAL.md).
- **Itália:** [Portale Antenati](https://antenati.cultura.gov.it), com registro civil a partir do século XIX, conforme a região; depois o
  *comune* e a paróquia de origem.
- **Espanha:** arquivos diocesanos para os livros da Igreja; registro civil desde 1871; [PARES](https://pares.cultura.gob.es) para os
  arquivos do Estado.
- **Alemanha e Europa Central:** [Matricula](https://data.matricula-online.eu) para católicos, grátis; Archion para protestantes, pago; listas de
  passageiros de Hamburgo e Bremen. As fronteiras mudaram, e o arquivo pode estar em outro país.
- **Japão:** *koseki*, o registro da família, pedido no município de origem; listas de navios e o Museu Histórico da Imigração Japonesa.
- **Líbano e Síria:** registros de estrangeiros e naturalização no Brasil; igrejas maronita, melquita e ortodoxa. O nome costuma ter sido
  aportuguesado: procure o original.

## 11. O que nunca fazer

- Copiar a árvore de alguém como se fosse fato.
- Juntar duas pessoas só porque o nome e a época combinam.
- Completar um nome ilegível.
- Apagar a versão que perdeu.
- Usar robô para baixar dados de sites que não permitem, ou burlar senha, pagamento ou CAPTCHA.
- Publicar a pasta da família.
