# Instalação

O mais simples é instalar só o Claude e deixar que ele cuide do resto. Se algo der errado, descreva o que apareceu na
tela: ele resolve com você.

## Windows

1. Baixe o ZIP do kit (botão **Code**, **Download ZIP**), clique nele com o botão direito e escolha **Extrair tudo**.
   Não trabalhe dentro do ZIP: o que for feito ali se perde.
2. Instale o Claude por [claude.com/download](https://claude.com/download). Serve o Windows 10 (versão 1809) ou mais novo.
   A parte que mexe em arquivos, a aba **Code**, pede uma assinatura paga.
3. Na aba **Code**, escolha **Local** e depois a pasta do kit. Confira se dentro dela aparece o arquivo `ABRIR-ARVORE`.
   Às vezes a extração cria uma pasta dentro de outra com o mesmo nome; a certa é a de dentro.
4. Escreva: **Vamos começar.**

O site precisa do **Python**, um programa gratuito. O Claude verifica se ele existe e pede para instalar. Para fazer à mão,
baixe de [python.org](https://www.python.org/downloads/) e, na primeira tela, marque a opção que acrescenta o Python ao
**PATH**. Na primeira vez que o site abre, ele baixa duas bibliotecas e demora um pouco mais.

**Avisos que podem aparecer**

- *«O Windows protegeu o computador»* ao abrir `ABRIR-ARVORE`: acontece com arquivos baixados da internet. Clique em
  **Mais informações** e em **Executar assim mesmo**, ou peça ao Claude para abrir o site.
- *O firewall pergunta sobre o Python:* pode negar. O site funciona só dentro do computador.
- *Uma janela preta fica aberta:* é o site funcionando. Feche-a quando terminar.
- *O Claude sugere instalar o «Git»:* é recomendado no Windows, mas não obrigatório.

## Mac

1. Baixe e abra o ZIP. Mova a pasta para Documentos.
2. Instale o Claude, abra a aba **Code**, **Local**, e escolha a pasta.
3. Escreva: **Vamos começar.**

`abrir-arvore.command` faz o mesmo que o `ABRIR-ARVORE` do Windows. Se o Mac se recusar a abri-lo, peça ao Claude para
abrir o site.

## Linux

Precisa de Python 3.10 ou mais novo. No Debian e no Ubuntu, também do pacote `python3-venv`. Para abrir o site:
`python3 abrir.py`.

## Permissões

O Claude pede licença antes de mexer em arquivos ou rodar programas. Leia o que ele pretende fazer e, se não entender,
pergunte: «o que isso faz?». Antes de cada mudança, a árvore anterior é guardada, e «desfaça a última mudança» a traz de volta.

## Trocar por uma versão nova do kit

1. Peça uma cópia de segurança.
2. Baixe o kit novo e descompacte **em outra pasta**.
3. Copie `minha-familia` e `copias-de-seguranca` da pasta antiga para a nova.
4. Abra a pasta nova no Claude e diga: «Troquei o kit. Confira a minha árvore.»

Só apague a pasta antiga depois de ver que está tudo na nova.
