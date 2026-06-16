"""
Testes de concorrência simulada.

Em produção, o DynamoDB garante atomicidade via ConditionExpression.
Aqui simulamos o comportamento esperado: apenas uma das requisições
concorrentes com o mesmo request_id deve ser aceita.
"""
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch

from botocore.exceptions import ClientError

from conftest import make_event


def make_conditional_error():
    return ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException", "Message": ""}},
        "PutItem",
    )


def test_apenas_uma_requisicao_concorrente_aceita():
    call_count = {"n": 0}
    lock = threading.Lock()

    def put_item_side_effect(**kwargs):
        with lock:
            call_count["n"] += 1
            if call_count["n"] > 1:
                raise make_conditional_error()

    import lambda_function

    with patch("lambda_function._get_dynamodb") as mock_get_dynamo, \
         patch("lambda_function._get_sqs") as mock_get_sqs:

        mock_table = MagicMock()
        mock_table.put_item.side_effect = put_item_side_effect
        mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=mock_table))
        mock_sqs_client = MagicMock()
        mock_get_sqs.return_value = mock_sqs_client

        event = make_event({
            "request_id": "REQ-CONC-001",
            "aluno_id": "ALUNO-888",
            "disciplina_id": "DISC-999",
        })

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(lambda_function.lambda_handler, event, {}) for _ in range(2)]
            results = [f.result() for f in futures]

        status_codes = sorted([r["statusCode"] for r in results])
        assert 201 in status_codes
        assert 409 in status_codes
        assert mock_sqs_client.send_message.call_count == 1


def test_requisicoes_concorrentes_ids_distintos_todas_aceitas():
    import lambda_function

    with patch("lambda_function._get_dynamodb") as mock_get_dynamo, \
         patch("lambda_function._get_sqs") as mock_get_sqs:

        mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=MagicMock()))
        mock_get_sqs.return_value = MagicMock()

        events = [
            make_event({"request_id": f"REQ-CONC-{i}", "aluno_id": "ALUNO-1", "disciplina_id": "DISC-1"})
            for i in range(5)
        ]

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(lambda_function.lambda_handler, e, {}) for e in events]
            results = [f.result() for f in futures]

        assert all(r["statusCode"] == 201 for r in results)
