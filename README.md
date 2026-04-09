# Desafio Jeitto - Wizard Intelligence Network
Este repositório foi criado com base no cenário 1 do desafio proposto pelo @Kailimadev (https://github.com/kailimadev/sre-backend-arena).
Este repositório contém um microserviço em Python que carrega dados de personagens da API do Harry Potter, constrói um cache em memória e expõe um endpoint de busca ultra-rápido por nome. Monitoramento é realizado pelo Prometheus e exposto no Grafana. 

## Visão Geral

- Serviço HTTP baseado em `FastAPI`.
- Carrega dados de personagens externas da API Externa https://hp-api.onrender.com/api/characters ao iniciar.
- Monta um cache em memória (`dict`) para responder consultas em `O(1)`.
- Expõe endpoints de saúde, busca de bruxo e métricas Prometheus.
- Projetado para Kubernetes com readiness/liveness probes e autoscaling.

## Arquitetura

- `src/app/app.py`: código principal do serviço.
- `src/app/Dockerfile`: imagem container para execução.
- `src/app/requirements.txt`: dependências do Python.
- `k8s/`: manifestos de rede, monitoramento e serviço Kubernetes.
- `src/app/deployment.yaml`: deployment do pod no cluster.
- `src/app/hpa.yaml`: autoscaler horizontal baseado em CPU.
- `locust/teste_carga.py`: cenário de carga para testar endpoints.

## Como Funciona

1. O app carrega `HP_API_URL` do ambiente.
2. No `startup` do FastAPI, o serviço faz uma requisição assíncrona à API externa.
3. Os registros são transformados em um cache em memória com chaves em minúsculas.
4. Cada personagem recebe um `powerScore` determinístico via `zlib.adler32`.
5. O endpoint `/health` só retorna `ready` após o cache estar pronto.

## Endpoints

- `GET /health`
  - Retorna `503` enquanto o cache está sendo inicializado.
  - Retorna `200` quando pronto, incluindo `total_wizards`.
- `GET /wizard/{name}`
  - Busca um bruxo pelo nome (case-insensitive).
  - Retorna `404` se não encontrado.
- `/metrics`
  - Métricas Prometheus automaticamente expostas pela instrumentação.

## Variáveis de Ambiente

- `HP_API_URL`: URL da API externa de Harry Potter.
- `APP_PORT`: porta em que o app roda (padrão `8080`).
- `API_TIMEOUT`: timeout para a requisição externa (padrão `20.0`).

## Execução Local

1. Instale as dependências:

   ```bash
   cd src/app
   python -m pip install -r requirements.txt
   ```

2. Defina as variáveis de ambiente, por exemplo:

   ```powershell
   $env:HP_API_URL = "https://hp-api.onrender.com/api/characters"
   $env:APP_PORT = "8000"
   $env:API_TIMEOUT = "20"
   ```

3. Execute o serviço:

   ```bash
   uvicorn app:app --host 0.0.0.0 --port 8000
   ```

## Docker

Para criar a imagem:

```bash
cd src/app
docker build -t wizard-api:v2 .
```

Para rodar o container:

```bash
docker run -e HP_API_URL="https://hp-api.onrender.com/api/characters" -p 8000:8000 wizard-api:v2
```

## Kubernetes

O serviço já possui suporte para deployment e HPA:

- `src/app/deployment.yaml`
- `src/app/hpa.yaml`
- `k8s/service.yaml`, `k8s/ingress.yaml`, `k8s/middlewares.yaml`, `k8s/blackbox-monitoring.yaml`

O deployment usa probes em `/health` e configura limites de CPU/memória. O HPA escala entre `2` e `6` réplicas com base em utilização média de CPU de `60%`.

## Helm

O serviço inclui um Helm chart completo para facilitar o deployment no Kubernetes:

- `helm/wizard-api/`: chart do serviço wizard-api
- `helm/wizard-api/Chart.yaml`: metadados do chart
- `helm/wizard-api/values.yaml`: valores configuráveis
- `helm/wizard-api/templates/`: templates dos recursos Kubernetes

### Instalação via Helm

1. Instale o chart:

   ```bash
   helm install wizard-api ./helm/wizard-api
   ```

2. Atualize os valores se necessário:

   ```bash
   helm upgrade wizard-api ./helm/wizard-api --set replicaCount=5
   ```

3. Verifique o status:

   ```bash
   helm status wizard-api
   ```

### Valores Configuráveis

- `replicaCount`: número de réplicas (padrão: 3)
- `image.repository`: repositório da imagem Docker
- `image.tag`: tag da imagem
- `resources`: limites e requests de CPU/memória
- `autoscaling`: configuração do HPA
- `env`: variáveis de ambiente
- `ingress`: configuração de ingress (desabilitado por padrão)

## Testes de Carga

O `locust` está configurado em `locust/teste_carga.py` para:

- consultar `/api/health`
- consultar `/api/wizard/Harry%20Potter`

Use-o para validar performance e comportamento sob carga.

## Observações

- O cache em memória permite consultas rápidas e alta taxa de requisições.
- O serviço depende de uma API externa no startup; se a inicialização falhar, o pod permanece `NotReady` e o Kubernetes reiniciará.
- O nome do serviço no FastAPI é `Wizard Intelligence Network - SRE Edition`.
