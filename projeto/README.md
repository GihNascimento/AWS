# Sistema de Matrícula Distribuída – AWS

## 1. Descrição do Projeto

Sistema serverless de matrícula acadêmica construído sobre serviços gerenciados da AWS. Recebe requisições HTTP, valida os dados, persiste registros de forma idempotente no DynamoDB, publica eventos na SQS e registra todas as operações no CloudWatch Logs.

Nenhum dado real de alunos, professores ou turmas é utilizado.

---

## 2. Objetivo da Atividade

Demonstrar na prática a integração de serviços AWS (API Gateway, Lambda, DynamoDB, SQS e CloudWatch) em uma arquitetura distribuída orientada a eventos, aplicando conceitos de idempotência, segurança com menor privilégio e baixo custo operacional.

---

## 3. Arquitetura

```
Cliente
   │
   ▼ HTTP POST /matricula
API Gateway
   │
   ▼
AWS Lambda  ──1─▶  DynamoDB  (persistência idempotente)
            ──2─▶  Amazon SQS  (evento MATRICULA_CRIADA)
            ──3─▶  CloudWatch Logs  (automático)
```

O diagrama profissional está em `diagrams/arquitetura.png`.

---

## 4. Serviços AWS Utilizados

| Serviço | Função |
|---|---|
| API Gateway | Endpoint HTTP REST, roteamento e resposta padronizada |
| AWS Lambda | Lógica de negócio, validação e orquestração |
| DynamoDB | Armazenamento persistente com chave `request_id` |
| Amazon SQS | Fila de eventos para processamento assíncrono |
| CloudWatch Logs | Observabilidade e rastreamento de requisições |
| IAM | Controle de acesso com menor privilégio |

---

## 5. Estrutura de Diretórios

```
projeto/
├── lambda_function.py        # Código da função Lambda
├── requirements.txt          # Dependências Python
├── README.md                 # Esta documentação
├── tests/
│   ├── conftest.py           # Fixtures e helpers de teste
│   ├── test_success.py       # Teste 1 – matrícula bem-sucedida
│   ├── test_duplicate.py     # Teste 2 – requisição duplicada
│   ├── test_invalid_request.py  # Teste 3 e validações extras
│   ├── test_failures.py      # Falhas simuladas DynamoDB / SQS
│   └── test_concurrency.py   # Concorrência com mesmo/diferentes IDs
├── diagrams/
│   ├── gerar_diagrama.py     # Script para regenerar o PNG
│   └── arquitetura.png       # Diagrama gerado
└── exemplos/
    ├── request_success.json
    ├── request_duplicate.json
    └── request_invalid.json
```

---

## 6. Passo a Passo de Implantação (AWS Management Console)

### 6.1 Criar a Tabela DynamoDB

1. Acesse **DynamoDB → Tables → Create table**.
2. **Table name:** `matriculas`
3. **Partition key:** `request_id` (String)
4. **Table settings:** Customize → Capacity mode → **On-demand**.
5. Clique em **Create table**.

### 6.2 Criar a Fila SQS

1. Acesse **SQS → Create queue**.
2. **Type:** Standard
3. **Name:** `fila-matriculas`
4. Deixe as demais configurações padrão.
5. Clique em **Create queue** e copie a **URL da fila**.

### 6.3 Criar a Role IAM para a Lambda

1. Acesse **IAM → Roles → Create role**.
2. **Trusted entity:** AWS service → Lambda.
3. Adicione as políticas:
   - `AWSLambdaBasicExecutionRole` (CloudWatch Logs)
   - Crie uma política inline com o JSON abaixo:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:REGIAO:CONTA:table/matriculas"
    },
    {
      "Effect": "Allow",
      "Action": ["sqs:SendMessage"],
      "Resource": "arn:aws:sqs:REGIAO:CONTA:fila-matriculas"
    }
  ]
}
```

> Substitua `REGIAO` e `CONTA` pelos valores reais da sua conta AWS.

4. **Role name:** `lambda-matricula-role`
5. Clique em **Create role**.

### 6.4 Criar a Função Lambda

1. Acesse **Lambda → Create function**.
2. **Author from scratch**
3. **Function name:** `matricula-handler`
4. **Runtime:** Python 3.12
5. **Permissions:** Use an existing role → `lambda-matricula-role`
6. Clique em **Create function**.
7. Na aba **Code**, substitua o conteúdo de `lambda_function.py` pelo código do arquivo `lambda_function.py` deste projeto.
8. Na aba **Configuration → Environment variables**, adicione:
   - `DYNAMODB_TABLE` = `matriculas`
   - `SQS_QUEUE_URL` = `<URL copiada no passo 6.2>`
9. Ajuste **Memory** para **128 MB** e **Timeout** para **10 segundos**.
10. Clique em **Deploy**.

### 6.5 Criar a API Gateway

1. Acesse **API Gateway → Create API → HTTP API → Build**.
2. **Integrations:** Lambda → selecione `matricula-handler`.
3. **API name:** `api-matriculas`
4. **Routes:** POST `/matricula`
5. **Stage:** `$default` (Auto-deploy ativado).
6. Clique em **Create** e copie a **URL do endpoint** (ex.: `https://XXXXX.execute-api.REGIAO.amazonaws.com/matricula`).

---

## 7. Como Executar Testes Manuais

### Teste 1 – Matrícula criada com sucesso

```bash
curl -X POST https://SEU-ENDPOINT/matricula \
  -H "Content-Type: application/json" \
  -d @exemplos/request_success.json
```

Resposta esperada (`201 Created`):
```json
{
  "mensagem": "Matrícula criada com sucesso",
  "request_id": "REQ-001",
  "aluno_id": "ALUNO-123",
  "disciplina_id": "DISC-456"
}
```

### Teste 2 – Requisição duplicada

```bash
curl -X POST https://SEU-ENDPOINT/matricula \
  -H "Content-Type: application/json" \
  -d @exemplos/request_duplicate.json
```

Resposta esperada (`409 Conflict`):
```json
{
  "erro": "Matrícula já registrada para este request_id"
}
```

### Teste 3 – Requisição inválida

```bash
curl -X POST https://SEU-ENDPOINT/matricula \
  -H "Content-Type: application/json" \
  -d @exemplos/request_invalid.json
```

Resposta esperada (`400 Bad Request`):
```json
{
  "erro": "Campo obrigatório ausente: disciplina_id"
}
```

---

## 8. Como Executar Testes Automatizados

```bash
# Instalar dependências de teste (sem precisar de conta AWS)
pip install pytest boto3

# Rodar todos os testes
cd projeto
pytest tests/ -v

# Rodar suite específica
pytest tests/test_success.py -v
pytest tests/test_duplicate.py -v
pytest tests/test_invalid_request.py -v
pytest tests/test_failures.py -v
pytest tests/test_concurrency.py -v
```

Os testes usam `unittest.mock` e não consomem recursos reais da AWS.

---

## 9. Como Verificar Logs no CloudWatch

1. Acesse **CloudWatch → Log groups**.
2. Abra o grupo `/aws/lambda/matricula-handler`.
3. Clique no log stream mais recente.
4. Busque por `request_id` para rastrear uma requisição específica.

Exemplos de entradas de log:

```
[INFO] Requisição recebida: {"body": "..."}
[INFO] Registro persistido no DynamoDB: request_id=REQ-001
[INFO] Evento publicado na SQS: request_id=REQ-001
[INFO] Matrícula criada com sucesso: request_id=REQ-001 ...
```

Para duplicata:
```
[INFO] Matrícula duplicada detectada para request_id=REQ-001
```

---

## 10. Como Verificar Registros no DynamoDB

1. Acesse **DynamoDB → Tables → matriculas**.
2. Clique em **Explore table items**.
3. Localize o item pelo `request_id` desejado.

Estrutura esperada do item:
```json
{
  "request_id": "REQ-001",
  "aluno_id": "ALUNO-123",
  "disciplina_id": "DISC-456",
  "timestamp": "2024-01-15T10:30:00+00:00"
}
```

---

## 11. Como Verificar Mensagens na SQS

1. Acesse **SQS → fila-matriculas**.
2. Clique em **Send and receive messages → Poll for messages**.
3. Clique em uma mensagem para ver o corpo:

```json
{
  "request_id": "REQ-001",
  "aluno_id": "ALUNO-123",
  "disciplina_id": "DISC-456",
  "evento": "MATRICULA_CRIADA"
}
```

> Mensagens consumidas via polling são removidas da fila. Para preservá-las, utilize visibility timeout alto.

---

## 12. Checklist de Limpeza dos Recursos

Execute nesta ordem para evitar erros de dependência:

- [ ] **API Gateway:** API Gateway → selecionar `api-matriculas` → Actions → Delete
- [ ] **Lambda:** Lambda → Functions → `matricula-handler` → Actions → Delete function
- [ ] **DynamoDB:** DynamoDB → Tables → `matriculas` → Delete
- [ ] **SQS:** SQS → `fila-matriculas` → Delete
- [ ] **CloudWatch Logs:** CloudWatch → Log groups → `/aws/lambda/matricula-handler` → Delete log group
- [ ] **IAM Role:** IAM → Roles → `lambda-matricula-role` → Delete
- [ ] **IAM Policy inline:** deletada automaticamente com a role acima

---

## 13. Idempotência

A idempotência é garantida pela combinação de dois mecanismos:

1. **`request_id` como chave primária (Partition Key)** no DynamoDB — cada matrícula é identificada unicamente por esse campo.
2. **`ConditionExpression: attribute_not_exists(request_id)`** na operação `put_item` — o DynamoDB rejeita atomicamente a inserção se o item já existir, lançando `ConditionalCheckFailedException`.

Quando esse erro é capturado, a Lambda:
- Não envia nenhuma mensagem à SQS.
- Registra a tentativa no CloudWatch.
- Retorna HTTP `409 Conflict`.

Esse comportamento garante que requisições repetidas (por retry de rede, duplo clique etc.) nunca criem registros ou eventos duplicados.

---

## 14. Segurança

- **Menor privilégio:** a role IAM da Lambda possui apenas `dynamodb:PutItem` na tabela `matriculas` e `sqs:SendMessage` na fila `fila-matriculas`. Nenhuma permissão de leitura, scan ou delete é concedida.
- **Sem credenciais no código:** acesso aos serviços via SDK com credenciais injetadas automaticamente pelo IAM (Instance Profile da Lambda).
- **Não exposição de erros internos:** mensagens de erro retornadas ao cliente são genéricas. Detalhes técnicos ficam apenas nos logs do CloudWatch.
- **Validação rigorosa de entrada:** tipo, presença, valor nulo, espaços e tamanho máximo são verificados antes de qualquer operação nos serviços AWS.

---

## 15. Otimização de Custos

| Recurso | Configuração econômica |
|---|---|
| DynamoDB | On-demand (cobra por operação, sem capacidade provisionada ociosa) |
| SQS Standard | Primeiros 1 milhão de requests/mês gratuitos; custo marginal após isso |
| Lambda | 128 MB de memória; timeout de 10s; cobra apenas pelo tempo de execução |
| CloudWatch Logs | Apenas logs de nível INFO e ERROR; sem dashboards ou alarmes pagos adicionais |
| API Gateway | HTTP API (mais barato que REST API) |

Para a carga desta atividade, todos os recursos ficam dentro do **AWS Free Tier** e o custo real tende a ser zero.
