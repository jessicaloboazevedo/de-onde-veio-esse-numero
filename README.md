# De onde veio esse número?

Um fone de R$ 265,90 entrou na planilha por R$ 26.590,00, porque alguém esqueceu a vírgula. Se ninguém olhar, a loja acha que vendeu muito mais do que vendeu, e o gráfico sai bonito do mesmo jeito.

Este é o meu Data Pilot, um painel de vendas com uma conversa do lado. A pergunta vai do jeito que você falaria, a IA escolhe qual conta pedir e quem calcula é o Python. Antes de a resposta aparecer, o app confere de onde veio cada número dela.

Fiz para o bootcamp Santander Dados com Python e IA, da DIO. As vendas são fictícias.

![Painel com receita, pedidos, ticket médio e receita por mês](prints/painel.jpg)

## De onde veio a ideia

Imagina que um auditor bate na porta e pergunta por que você tomou aquela decisão. Você consegue mostrar? Com um painel é a mesma coisa. Se alguém perguntar de onde saiu a receita de outubro, "foi a IA que disse" não serve de resposta.

Então a conferência acontece duas vezes, uma na planilha e outra no texto da IA. E a linha que fica em dúvida espera uma pessoa, porque não dá para ser tudo pela inteligência artificial.

## A planilha

São 611 linhas. Oito eram cópias e saíram, 30 ficaram em quarentena com o motivo escrito e sobraram 573.

Somando os pedidos concluídos do jeito que vieram, a receita daria R$ 907.978,65. Com o que sobrou, dá R$ 726.282,30. Só dois preços sem a vírgula respondem por mais de 150 mil dessa diferença. Tem também data no mês 13, quantidade escrita "dois" e preço "grátis".

As regras são sete e ficam em [regras_vendas.yaml](config/regras_vendas.yaml), um arquivo de texto que dá para mudar sem programar. Seis tiram a linha da conta. A outra, de produto em categoria trocada, só avisa. Quando o mesmo pedido aparece com dois conteúdos diferentes, os dois vão para a quarentena, porque o programa não tem como saber qual é o certo.

E ele acha mesmo os erros? Dá para medir, porque eles foram plantados de propósito por [gerar_vendas.py](dados/gerar_vendas.py) e estão anotados no [gabarito](dados/gabarito.csv). Dos 39, ele achou os 39. As únicas linhas boas que foram junto para a quarentena são três, a versão certa de cada pedido em conflito.

![Tela de qualidade, com o que falhou e as linhas em quarentena](prints/qualidade.jpg)

## A resposta da IA

A IA não pode inventar número. Se ela não sabe, tem que dizer que não sabe. Só que escrever isso na instrução não garante nada, então o app confere depois. Cada número da frase precisa existir no que o Python calculou. Se aparecer um sem origem, a frase não vai para a tela e no lugar dela entra a conta.

Foram 13 perguntas com a IA ligada, e os números bateram com o painel. Uma delas era sobre o lucro, que não existe na planilha, e ela respondeu que não tinha esse dado.

![Conversa com duas perguntas respondidas e o aviso de que os números conferem](prints/conversa.jpg)

São quatro as contas que ela pode pedir.

- `resumo_vendas` traz receita, pedidos, ticket médio, clientes, receita por cliente e cancelamento.
- `receita_por_mes` mostra a evolução, o melhor e o pior mês.
- `ranking_receita` diz quem mais vende, por cidade, produto, categoria ou canal.
- `qualidade_dos_dados` conta quantas linhas foram lidas, quantas ficaram em quarentena e por quê.

As três primeiras aceitam categoria e período, então dá para perguntar só de móveis no primeiro semestre.

## O que mudei em relação à aula

O professor Guilherme termina a aula com quatro sugestões, e fiz as quatro. Entraram a receita média por cliente, as cinco cidades que mais vendem, perguntas com período e este texto com os prints.

O que é diferente mesmo são as duas conferências. A ideia não é só minha. Quarentena de linha ruim outros projetos já fazem, e barrar número sem origem também existe, por exemplo no [DataPilot do strangefirm](https://github.com/strangefirm/DataPilot). Aqui as duas ficam no mesmo app, e o gabarito deixa medir se a primeira funciona.

## O que ainda falha

A conferência olha o número e não a frase. Tem um exemplo disso na própria aula. A IA resumiu as vendas dizendo que todos os pedidos tinham sido finalizados e, logo depois, que 23,64% foram cancelados. Os números existiam, a frase é que estava errada. Uma frase parecida, testada aqui, também passou.

Teve um erro que deu para corrigir. Quando a pergunta era se os dados são confiáveis, a IA respondia "sim" e não contava das 30 linhas em quarentena. Agora ela diz quantas foram lidas, quantas entraram e quantas ficaram de fora, e quem julga é você.

Preço errado por pouco também passa, porque a regra só desconfia acima de três vezes o normal do produto. E o modelo gratuito é lento. Teve resposta que levou 46 segundos.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python src/preparar.py
streamlit run src/app.py
```

Para a conversa, coloque a sua chave do [OpenRouter](https://openrouter.ai) no `.env`, que está no `.gitignore` e não vai para o repositório. O painel e a tela de qualidade funcionam sem chave. Os testes rodam com `python -m pytest`.
