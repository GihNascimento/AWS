import json
import logging
import os
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TABLE_NAME = os.environ.get("DYNAMODB_TABLE", "matriculas")
QUEUE_URL = os.environ.get("SQS_QUEUE_URL", "")

# Clientes inicializados de forma lazy para facilitar testes unitários com mocks
dynamodb = None
sqs = None


def _get_dynamodb():
    global dynamodb
    if dynamodb is None:
        dynamodb = boto3.resource("dynamodb")
    return dynamodb


def _get_sqs():
    global sqs
    if sqs is None:
        sqs = boto3.client("sqs")
    return sqs

MAX_FIELD_LENGTH = 100


def lambda_handler(event, context):
    logger.info("Requisição recebida: %s", json.dumps(event))

    try:
        body = parse_body(event)
    except ValueError as e:
        logger.warning("Corpo da requisição inválido: %s", str(e))
        return response(400, {"erro": str(e)})

    try:
        validate(body)
    except ValueError as e:
        logger.warning("Falha de validação: %s", str(e))
        return response(400, {"erro": str(e)})

    request_id = body["request_id"]
    aluno_id = body["aluno_id"]
    disciplina_id = body["disciplina_id"]

    try:
        salvar_matricula(request_id, aluno_id, disciplina_id)
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "ConditionalCheckFailedException":
            logger.info("Matrícula duplicada detectada para request_id=%s", request_id)
            return response(409, {"erro": "Matrícula já registrada para este request_id"})
        logger.error("Falha ao salvar no DynamoDB: %s", str(e))
        return response(500, {"erro": "Erro interno ao registrar matrícula"})
    except Exception as e:
        logger.error("Exceção inesperada no DynamoDB: %s", str(e))
        return response(500, {"erro": "Erro interno"})

    try:
        publicar_evento(request_id, aluno_id, disciplina_id)
    except Exception as e:
        logger.error("Falha ao publicar evento na SQS para request_id=%s: %s", request_id, str(e))
        # Matrícula já foi salva; logar e seguir sem retornar 500 ao cliente
        # Fila é best-effort, o dado já está persistido com segurança

    logger.info("Matrícula criada com sucesso: request_id=%s aluno_id=%s disciplina_id=%s",
                request_id, aluno_id, disciplina_id)
    return response(201, {
        "mensagem": "Matrícula criada com sucesso",
        "request_id": request_id,
        "aluno_id": aluno_id,
        "disciplina_id": disciplina_id,
    })


def parse_body(event):
    raw = event.get("body")
    if raw is None:
        raise ValueError("Corpo da requisição ausente")
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        raise ValueError("JSON inválido no corpo da requisição")
    if not isinstance(parsed, dict):
        raise ValueError("O corpo deve ser um objeto JSON")
    return parsed


def validate(body):
    required = ["request_id", "aluno_id", "disciplina_id"]
    for field in required:
        if field not in body:
            raise ValueError(f"Campo obrigatório ausente: {field}")
        value = body[field]
        if value is None:
            raise ValueError(f"Campo '{field}' não pode ser nulo")
        if not isinstance(value, str):
            raise ValueError(f"Campo '{field}' deve ser uma string")
        if not value.strip():
            raise ValueError(f"Campo '{field}' não pode estar vazio ou conter apenas espaços")
        if len(value) > MAX_FIELD_LENGTH:
            raise ValueError(f"Campo '{field}' excede o limite de {MAX_FIELD_LENGTH} caracteres")


def salvar_matricula(request_id, aluno_id, disciplina_id):
    table = _get_dynamodb().Table(TABLE_NAME)
    timestamp = datetime.now(timezone.utc).isoformat()
    table.put_item(
        Item={
            "request_id": request_id,
            "aluno_id": aluno_id,
            "disciplina_id": disciplina_id,
            "timestamp": timestamp,
        },
        ConditionExpression="attribute_not_exists(request_id)",
    )
    logger.info("Registro persistido no DynamoDB: request_id=%s", request_id)


def publicar_evento(request_id, aluno_id, disciplina_id):
    mensagem = {
        "request_id": request_id,
        "aluno_id": aluno_id,
        "disciplina_id": disciplina_id,
        "evento": "MATRICULA_CRIADA",
    }
    _get_sqs().send_message(
        QueueUrl=QUEUE_URL,
        MessageBody=json.dumps(mensagem),
    )
    logger.info("Evento publicado na SQS: request_id=%s", request_id)


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }
