# locust-performance

Estudo de teste de carga com [Locust](https://docs.locust.io/) 2.48.0. Cada arquivo descreve o comportamento de um usuário virtual. O Locust multiplica esse usuário até a carga pedida na interface ou na linha de comando.

O alvo padrão é o [httpbin](https://httpbin.org), um serviço público só para treino. Troque `host` na classe quando for testar outra API.

## Estrutura

```text
locust-performance/
├── locustfile.py        # exemplo 1: um usuário, uma rota
├── locustfile_auth.py   # exemplo 2: login e duas rotas com peso
├── requirements.txt     # Locust 2.48.0
├── .gitignore           # ignora .venv, cache, histórico e reports/
├── .venv/               # ambiente virtual (não vai para o git)
└── reports/             # relatórios gerados pelo teste (não vai para o git)
```

### `locustfile.py`

Classe `SiteUser`. Um único `@task` faz `GET /`. Entre uma chamada e a próxima, o usuário espera de 1 a 3 segundos (`wait_time = between(1, 3)`).

### `locustfile_auth.py`

Classe `ApiUser`. O fluxo tem três partes:

| Peça | Quando roda | O que faz |
| --- | --- | --- |
| `on_start` | Uma vez por usuário, antes das tasks | `POST /post`, nomeado `/login`, e guarda o token |
| `listar_itens` (`@task(3)`) | Cerca de 3 de cada 4 requests | `GET /get`, nomeado `/itens` |
| `criar_pedido` (`@task(1)`) | Cerca de 1 de cada 4 requests | `POST /post`, nomeado `/pedidos` |

O `name=` separa essas chamadas na tabela de estatísticas. Sem ele, os dois `POST /post` (login e pedido) apareceriam na mesma linha. O httpbin apenas devolve o JSON enviado; numa API real o token viria de um campo como `access_token`.

## Como rodar

Python 3.13. Na primeira vez:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Interface web do exemplo 1. Abra `http://localhost:8089`, informe os usuários e o spawn rate, e dê start:

```powershell
locust -f locustfile.py
```

Exemplo com login:

```powershell
locust -f locustfile_auth.py
```

Teste curto sem interface (2 usuários, 20 segundos):

```powershell
locust -f locustfile.py --headless -u 2 -r 1 -t 20s
locust -f locustfile_auth.py --headless -u 2 -r 1 -t 20s
```

Na tabela, leia **reqs/s**, **failures**, a **mediana** e o **percentil 95**. No exemplo 2, `/login` fica em um request por usuário, e `/itens` aparece perto de três vezes mais que `/pedidos`.

## Relatórios

Cada execução produz o mesmo conjunto de números em quatro lugares: a tela, a interface web, um HTML e arquivos para planilha ou script.

### Durante o teste

Com a interface aberta em `http://localhost:8089`, a tabela e os gráficos atualizam ao vivo: usuários ativos, requests por segundo, falhas e tempo de resposta. Dá para baixar o HTML e os CSVs por ali, sem passar flag nenhuma. O histórico recente da interface fica em `.locust_history`, que o git ignora.

No modo `--headless`, o terminal imprime a tabela de tempos em tempos e, no fim, o resumo com percentis. `--only-summary` deixa só esse resumo final.

### No fim do teste

```powershell
locust -f locustfile_auth.py --headless -u 10 -r 2 -t 30s --html "reports/auth_{u}_{r}_{t}.html" --csv reports/auth --json-file reports/auth.json
```

`{u}`, `{r}` e `{t}` no nome do HTML viram usuários, spawn rate e duração. Neste comando o arquivo sai como `reports/auth_10_2_30.html`. A pasta `reports/` é criada sozinha e está no `.gitignore`.

| Arquivo | O que contém |
| --- | --- |
| `reports/auth_10_2_30.html` | Página para abrir no navegador: resumo, tabela por rota, percentis, falhas, exceções e gráficos |
| `reports/auth_stats.csv` | Total da rodada por rota: quantidade, falhas, média, mínimo, máximo, mediana, tamanho da resposta, RPS e percentis |
| `reports/auth_stats_history.csv` | Série ao longo do tempo, uma linha por segundo. Sem flag extra, só o agregado. Com `--csv-full-history`, uma linha por rota a cada segundo |
| `reports/auth_failures.csv` | Falha de request: método, nome, erro, ocorrências, primeira e última vez |
| `reports/auth_exceptions.csv` | Exceção de Python no seu código: contagem, mensagem e traceback. O `--help` cita três CSVs; a versão 2.48 também grava este |
| `reports/auth.json` | O resumo final em JSON |

`--json` imprime esse JSON no terminal. Junto com `--headless` e `--skip-log`, a saída fica só com o JSON, pronta para outro script ler.

Os percentis gravados são 50, 66, 75, 80, 90, 95, 98, 99, 99.9, 99.99 e 100. Eles são aproximados: o Locust agrupa os tempos em faixas em vez de guardar cada amostra. Para decidir se a API aguentou, os números que mais importam são falhas, mediana e percentil 95. A média esconde a cauda lenta.

O relatório descreve uma execução. Ele não compara com a rodada anterior nem aplica sozinho uma regra do tipo "falhe se o p95 passar de 500 ms". `--exit-code-on-error 1` faz o processo sair com erro quando houve falha de request. Um limite de latência entra num hook do Locust ou na leitura do JSON, no script que chama o teste.

## Benefícios

- O cenário é Python comum. Dá para fazer login, guardar token, ler CSV, usar `if` e chamar biblioteca. O teste fica no git e passa por review como o resto do código.
- O modelo é o de um usuário: `@task` com peso, `wait_time` e `on_start`. A carga descreve comportamento, com pausa e proporção entre rotas.
- Cada usuário é uma greenlet do gevent. Uma máquina aguenta muitos usuários parados à espera de rede.
- A interface mostra a carga enquanto ela acontece. Dá para subir ou descer usuários no meio do teste.
- HTML, CSV e JSON saem da mesma execução. O HTML serve para ler; o CSV e o JSON servem para planilha e CI.
- `--headless`, `--run-time` e `--exit-code-on-error` encaixam o teste num pipeline.
- Para carga maior que uma máquina, um processo `--master` recebe vários `--worker`. Os workers executam o mesmo locustfile.
- HTTP é o caminho padrão (`HttpUser`), e o pacote também traz clientes para Socket.IO, MQTT, Postgres, MongoDB e outros em `locust.contrib`. Protocolo novo é uma classe `User` sua.
- `name=` agrupa URLs diferentes na mesma linha da estatística. `catch_response` marca falha de negócio mesmo quando o HTTP voltou 200.
- É código aberto. Não há licença por usuário virtual.
- `--otel` exporta a execução em OpenTelemetry, se houver um coletor configurado.

## Limitações

- Quem escreve o cenário precisa de Python. A instalação padrão não traz gravador de navegação nem editor visual de fluxo.
- Um processo Locust ocupa um núcleo. O gevent paraleliza espera de rede; trabalho pesado dentro do locustfile (muita CPU ou parse grande) segura a vazão desse processo. No Windows, a flag `--processes`, que abre vários núcleos na mesma máquina, não existe. Vários núcleos aqui pedem vários processos `--worker` apontando para um `--master`.
- O cliente HTTP padrão passa pelo `requests`. `FastHttpUser` empurra mais requests por processo e aceita menos recursos do `requests`.
- Os percentis são aproximados. Comparar um p99 desta ferramenta com o p99 de outra, casa decimal por casa decimal, não fecha.
- O relatório é de uma rodada. Não há histórico entre execuções, comparação lado a lado nem meta de latência pronta. Isso fica no seu pipeline.
- Subir o modo distribuído é operação sua: mesmas versões, rede entre master e workers, e o locustfile disponível em cada máquina.
- O teste mede o protocolo que você programou, em geral HTTP. Ele não abre um Chrome, não executa JavaScript e não mede renderização de página. Carga de navegador real pede integração extra, como Playwright, e cada usuário custa muito mais máquina.
- Token, CSRF e id que mudam a cada resposta são extraídos no seu código. O Locust não grava o fluxo e preenche isso sozinho.
- A carga sai de verdade para o `host` configurado. O httpbin serve para aprender; apontar muitos usuários para produção é uma decisão à parte, e a ferramenta não pergunta de novo.
