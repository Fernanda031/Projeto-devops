# Sistema de Biblioteca

Projeto da disciplina Integração DevOps (Ciência da Computação 2026_2) — Prof. Danilo Silva.

Sistema de gestão de biblioteca: cadastro de livros (estoque), empréstimo e devolução, com pipeline completo de CI/CD, segurança automatizada (DevSecOps) e observabilidade.

## Stack

- **Backend:** Python (FastAPI)
- **Banco de dados:** MySQL (SQLite em memória nos testes/CI)
- **Testes:** pytest
- **CI/CD:** GitHub Actions
- **Containerização:** Docker / Docker Compose
- **Registry:** GitHub Container Registry (GHCR)
- **Segurança:** Bandit (SAST) e Trivy (dependências, segredos e imagem)
- **Observabilidade:** Prometheus (métricas), Grafana (dashboard) e logs estruturados em JSON

## Arquitetura da solução

```mermaid
flowchart LR
    U[Usuário / gerar_trafego.py] -->|HTTP :8000| APP[API FastAPI<br/>/books /loans /health /version /metrics]
    APP -->|SQLAlchemy| DB[(MySQL 8.0)]
    PROM[Prometheus :9090] -->|coleta /metrics a cada 5s| APP
    GRAF[Grafana :3000<br/>dashboard provisionado] -->|consultas PromQL| PROM
    APP -->|logs JSON por requisição| LOGS[stdout do contêiner<br/>docker compose logs]
```

Todos os serviços sobem juntos com o `docker-compose.yml`. O app só inicia depois que o MySQL fica saudável (healthcheck), e o Grafana já sobe com a fonte de dados e o dashboard configurados por arquivo, sem nenhuma configuração manual.

## Diagrama do pipeline

```mermaid
flowchart TD
    A[Commit em branch curta] --> B[Pull Request para main]
    B --> CI{CI - ci.yml}
    CI --> T[build-and-test<br/>pytest + build da imagem]
    CI --> S[compose-smoke-test<br/>sobe app + MySQL]
    CI --> SEC[security-scan<br/>Bandit + Trivy repo + Trivy imagem]
    T --> R{Todos verdes<br/>e revisão aprovada?}
    S --> R
    SEC --> R
    R -->|não| X[Merge bloqueado]
    R -->|sim| M[Merge na main]
    M --> TAG[Tag vX.Y.Z]
    TAG --> CD{CD - cd.yml}
    CD --> P[build-and-push<br/>imagem no GHCR]
    P --> D[deploy-homologacao<br/>smoke test /health, /version e /metrics]
    D --> OBS[Prometheus coleta métricas<br/>Grafana exibe o dashboard]
    D -->|falha| RB[rollback.yml<br/>restaura versão estável]
```

## Estrutura do projeto

```
Projeto-devops/
├── app/
│   ├── main.py          # endpoints, métricas (/metrics) e logs estruturados
│   ├── models.py        # modelos (Book, Loan)
│   ├── schemas.py       # validação (Pydantic)
│   ├── crud.py          # regras de negócio
│   └── database.py      # conexão com o banco
├── tests/
│   ├── test_crud.py     # testes unitários
│   └── test_api.py      # testes de integração da API
├── observability/
│   ├── prometheus/      # configuração de coleta do Prometheus
│   └── grafana/         # fonte de dados e dashboard provisionados
├── scripts/
│   └── gerar_trafego.py # gera tráfego (e erros) para alimentar o dashboard
├── docs/
│   └── ROLLBACK.md      # simulação documentada de rollback
├── .github/workflows/
│   ├── ci.yml           # integração contínua + segurança
│   ├── cd.yml           # entrega contínua
│   └── rollback.yml     # rollback manual
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .trivyignore         # riscos aceitos e justificados
└── requirements.txt
```

## Execução local

Pré-requisito: Docker Desktop aberto e rodando.

1. Criar o arquivo de configuração a partir do modelo e definir senhas próprias:

```bash
cp .env.example .env     # no Windows: copy .env.example .env
```

| Variável | Uso |
|---|---|
| `MYSQL_DATABASE` | Nome do banco |
| `MYSQL_USER` | Usuário da aplicação |
| `MYSQL_PASSWORD` | Senha do usuário (obrigatória) |
| `MYSQL_ROOT_PASSWORD` | Senha root do MySQL (obrigatória) |
| `GRAFANA_PASSWORD` | Senha do usuário `admin` do Grafana (obrigatória) |

2. Subir toda a stack:

```bash
docker compose up --build
```

3. Acessar:

| Serviço | Endereço |
|---|---|
| API (documentação interativa) | http://localhost:8000/docs |
| Métricas da aplicação | http://localhost:8000/metrics |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (usuário `admin`, senha do `.env`) |

No Grafana, o dashboard **Biblioteca - Observabilidade** já aparece em *Dashboards*.

4. Gerar tráfego para o dashboard (em outro terminal, com Python instalado):

```bash
python scripts/gerar_trafego.py
```

O script faz requisições contínuas, incluindo erros propositais (404 e 400), para que os painéis de tráfego e taxa de erros mostrem dados. Pare com Ctrl+C.

5. Ver os logs estruturados da aplicação:

```bash
docker compose logs -f app
```

> **Observações:**
> - Se a porta 3306 já estiver em uso na sua máquina, o MySQL é exposto na 3307 (`3307:3306`). A aplicação acessa o banco pela rede interna do Docker.
> - Sem a variável `DATABASE_URL`, a aplicação usa SQLite local, o que permite rodar a API e os testes sem MySQL.

### Rodando os testes

```bash
pip install -r requirements.txt
pytest -v
```

## Estratégia de branches (Trunk-Based)

- `main`: branch principal, sempre estável e protegida.
- Desenvolvimento em branches curtas a partir da `main`: `feat/...`, `fix/...`, `test/...`, `docs/...`, `ci/...`.
- Toda mudança entra via Pull Request para `main`, com CI verde e revisão de outra pessoa do grupo.

## Divisão de funções da equipe

| Integrante | Função |
|---|---|
| Fernanda Soares Beleza | Desenvolvedora |
| Rafaela Silva | Qualidade |
| Isabella Santiago | Operações/Infraestrutura |

## Marco 1: Integração Contínua (CI) e Conteinerização Inicial

Para a avaliação do dia 09/09/2026, foi feito:
- Repositório Git estruturado em Trunk-Based, com proteção da branch principal;
- Código-fonte com testes automatizados;
- Pipeline de CI operacional.

## Marco 2: Infraestrutura como Código e Entrega Contínua

Para a avaliação do dia 04/11/2026, foi feito:
- Dockerfile otimizado;
- Orquestração com Docker Compose (aplicação + MySQL);
- Pipeline de CD com publicação no GHCR e deploy automático em homologação;
- Gestão de segredos com GitHub Secrets;
- Versionamento semântico e simulação documentada de rollback.

### Dockerfile
- Build multi-stage: as dependências são instaladas num estágio separado, e a imagem final contém só o necessário.
- Roda com usuário não-root (`appuser`).
- `HEALTHCHECK` consultando `GET /health`.
- Pacotes do sistema e ferramentas do pip atualizados na imagem final (correções apontadas pelo Trivy).
- `.dockerignore` evita enviar `venv`, testes e arquivos desnecessários ao build.
- O argumento `APP_VERSION` identifica a versão da imagem, exposta em `GET /version`.

### Pipelines (GitHub Actions)

| Workflow | Quando roda | O que faz |
|---|---|---|
| `ci.yml` | Push e Pull Request para `main` | Testes, build da imagem, smoke test do compose e varredura de segurança (Bandit e Trivy) |
| `cd.yml` | Criação de uma tag `vX.Y.Z` | Publica a imagem no GHCR e faz o deploy automático em homologação, com smoke test em `/health`, `/version` e `/metrics` |
| `rollback.yml` | Manual (Run workflow) | Restaura no ambiente de homologação a imagem da versão informada e valida com smoke test |

### Segredos
Nenhuma senha fica no código-fonte. Localmente, as credenciais vêm do `.env` (fora do Git). No pipeline de CD, vêm dos **GitHub Secrets** (`MYSQL_PASSWORD` e `MYSQL_ROOT_PASSWORD`). O login no registry usa o `GITHUB_TOKEN` automático.

### Versionamento semântico e releases
As versões seguem `vMAJOR.MINOR.PATCH`:
- `PATCH`: correção de bug (v1.0.1)
- `MINOR`: funcionalidade nova compatível (v1.1.0)
- `MAJOR`: mudança incompatível (v2.0.0)

Para publicar uma nova versão:
```bash
git checkout main
git pull
git tag v1.1.0
git push origin v1.1.0
```
A imagem fica disponível em `ghcr.io/fernanda031/projeto-devops:<versão>`. O deploy e o rollback usam sempre a versão explícita, nunca `latest`.

### Rollback
A simulação documentada (versão com falha detectada pelo smoke test e retorno para a versão estável) está em [docs/ROLLBACK.md](docs/ROLLBACK.md).

## Marco 3: DevSecOps e Observabilidade

Para a avaliação do dia 09/12/2026, foi feito:
- Pipeline DevSecOps com análise estática (SAST) e escaneamento de dependências e contêiner, com gate de segurança bloqueante;
- Aplicação instrumentada com métricas Prometheus e logs estruturados;
- Stack de observabilidade (Prometheus + Grafana) com dashboard provisionado;
- Documentação técnica completa, com arquitetura, pipeline e análise de riscos.

### Pipeline DevSecOps

O job `security-scan` do CI roda em todo Pull Request:

| Etapa | Ferramenta | O que verifica |
|---|---|---|
| SAST | Bandit | Falhas de segurança no código Python (`app/`), bloqueando achados de severidade média ou alta |
| Dependências e segredos | Trivy (`fs`) | Vulnerabilidades no `requirements.txt` e segredos expostos no repositório |
| Contêiner | Trivy (`image`) | Vulnerabilidades nos pacotes do sistema e do Python dentro da imagem Docker |

**Gate de segurança:** o Trivy roda com `exit-code: 1` e severidade `HIGH,CRITICAL`. Qualquer vulnerabilidade alta ou crítica com correção disponível faz o pipeline falhar e impede o merge. Riscos avaliados e aceitos pela equipe ficam registrados, com justificativa, no `.trivyignore`.

A action do Trivy está fixada numa versão específica (`aquasecurity/trivy-action@0.35.0`), e não numa referência móvel, para reduzir o risco de cadeia de suprimentos no próprio pipeline.

### Observabilidade e telemetria

**Métricas:** a biblioteca `prometheus-fastapi-instrumentator` expõe `GET /metrics`, que o Prometheus coleta a cada 5 segundos.

**Logs:** um middleware registra cada requisição como uma linha JSON com método, rota, status e duração:
```json
{"event": "http_request", "method": "GET", "path": "/books", "status": 200, "duration_ms": 3.42}
```

**Dashboard "Biblioteca - Observabilidade"** (Grafana, provisionado por arquivo):

| Painel | Indicador | Métrica (PromQL) |
|---|---|---|
| Latência p95 | Latência | `histogram_quantile(0.95, ...http_request_duration_highr_seconds_bucket...)` |
| Tráfego por rota | Tráfego | `sum(rate(http_requests_total[1m])) by (handler)` |
| Taxa de erros (4xx e 5xx) | Erros | razão entre requisições com status `4xx|5xx` e o total |
| Requisições por status | Erros / tráfego | `sum(rate(http_requests_total[1m])) by (status)` |
| CPU da aplicação | Recursos | `rate(process_cpu_seconds_total[1m])` |
| Memória da aplicação | Recursos | `process_resident_memory_bytes` |

O CD também valida a telemetria: depois do deploy em homologação, ele confere que o `/metrics` expõe `http_requests_total`.

### Fluxo da demonstração

Commit → Pull Request → CI (testes + SAST + scan de vulnerabilidades) → merge → tag de versão → CD (build, publicação no GHCR e deploy com smoke test) → métricas da nova versão no dashboard do Grafana.

## Relatório de análise de riscos e post-mortem

### Vulnerabilidades encontradas e tratamento

Na primeira execução do `security-scan`, o Trivy encontrou apenas vulnerabilidades de severidade alta (nenhuma crítica), todas com correção disponível:

| Origem | Pacote | Vulnerabilidades | Tratamento | Situação |
|---|---|---|---|---|
| `requirements.txt` | cryptography 42.0.7 | CVE-2026-26007, CVE-2026-69249, GHSA-537c-gmf6-5ccf | Atualizado (depois para 50.0.0, ver abaixo) | Corrigido |
| Imagem (sistema) | openssl, libssl3t64, openssl-provider-legacy | CVE-2026-107494, CVE-2026-124709 | `apt-get upgrade` na imagem final | Corrigido |
| Imagem (sistema) | libzstd1 | CVE-2026-124851 | `apt-get upgrade` na imagem final | Corrigido |
| Imagem (Python) | starlette 0.37.2 (dependência indireta do FastAPI) | CVE-2024-47874, CVE-2026-48818, CVE-2026-54283 | FastAPI atualizado, starlette >= 1.3.1 | Corrigido |
| Imagem (Python) | jaraco.context 5.3.0, wheel 0.45.1 | CVE-2026-23949, CVE-2026-24049 | pip, setuptools e wheel atualizados | Corrigido |
| Imagem (Python) | setuptools 70.3.0 | CVE-2025-47273 | Risco aceito no `.trivyignore` | Aceito |

**Observação:** a starlette não aparece no `requirements.txt`. Ela chega como dependência indireta do FastAPI, e só o scan da imagem a detectou. Isso mostra por que o projeto escaneia tanto as dependências declaradas quanto a imagem final.

**Risco aceito (CVE-2025-47273, setuptools):** uma cópia antiga do setuptools permanece na imagem base do Python, mesmo após a atualização do pacote. O setuptools só é usado na instalação de pacotes, não em tempo de execução da aplicação. A equipe avaliou o risco como baixo, registrou a exceção no `.trivyignore` e a revisará na próxima atualização da imagem base. As demais vulnerabilidades continuam bloqueando o pipeline.

### Riscos residuais conhecidos

| Risco | Impacto | Mitigação atual / próxima ação |
|---|---|---|
| API sem autenticação | Qualquer pessoa com acesso à rede pode cadastrar livros e empréstimos | Escopo acadêmico; próxima ação seria autenticação por token |
| Tráfego sem HTTPS no ambiente local | Dados trafegam sem criptografia | Em produção, usar proxy reverso com TLS |
| Grafana com usuário `admin` | Acesso total ao dashboard se a senha vazar | Senha obrigatória via `.env`, fora do Git |
| Ambiente de homologação simulado e descartável | Não representa todas as condições de produção | Smoke tests e rollback validados a cada versão |
| Novas vulnerabilidades publicadas após o merge | Imagem aprovada pode ficar vulnerável com o tempo | Scan roda em todo PR; recomenda-se agendar varreduras periódicas |

### Post-mortem 1: deploy da v1.0.1 com falha

| | |
|---|---|
| **Resumo** | A versão v1.0.1 foi publicada com o endpoint `/health` retornando erro 500. |
| **Detecção** | O smoke test pós-deploy do CD falhou e impediu que a versão fosse considerada saudável. |
| **Impacto** | Apenas em homologação; a `main` permaneceu estável. |
| **Resposta** | Execução do workflow manual de rollback para a versão 1.0.0, confirmada em `/version`. |
| **Causa** | Falha proposital, criada para simular e documentar o fluxo de rollback. |
| **Aprendizados** | O smoke test é a barreira que impede uma versão quebrada de seguir adiante, e imagens versionadas no registry permitem voltar sem novo build. |

A linha do tempo completa, com os links das execuções, está em [docs/ROLLBACK.md](docs/ROLLBACK.md).

### Post-mortem 2: gate de segurança bloqueando o merge

| | |
|---|---|
| **Resumo** | Ao ativar o gate de segurança (`exit-code: 1`), o próprio Pull Request que o ativava foi bloqueado. |
| **Detecção** | O Trivy encontrou a CVE-2026-69247 na cryptography 49.0.0, a versão recém-instalada para corrigir as vulnerabilidades anteriores, e depois a CVE-2025-47273 no setuptools da imagem. |
| **Impacto** | Nenhum em execução: o código vulnerável não chegou à `main`. |
| **Resposta** | Atualização da cryptography para 50.0.0, ajuste do Dockerfile e aceite documentado do risco do setuptools. |
| **Causa** | Vulnerabilidades novas são publicadas continuamente; uma versão "corrigida" hoje pode ficar vulnerável amanhã. |
| **Aprendizados** | O scan precisa rodar em todo PR, e não só uma vez. Exceções devem ser justificadas e revisadas, nunca usadas para desligar o scan. |