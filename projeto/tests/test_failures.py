"""Testes de falhas simuladas no DynamoDB e SQS."""
import json
from unittest.mock import MagicMock, patch

from botocore.exceptions import ClientError

from conftest import make_event


def make_dynamo_error(code="InternalServerError"):
    return ClientError(
        {"Error": {"Code": code, "Message": "Simulated error"}},
        "PutItem",
    )


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_falha_dynamodb_retorna_500(mock_get_dynamo, mock_get_sqs):
    mock_table = MagicMock()
    mock_table.put_item.side_effect = make_dynamo_error()
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=mock_table))
    mock_sqs_client = MagicMock()
    mock_get_sqs.return_value = mock_sqs_client

    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": "REQ-100", "aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )

    assert result["statusCode"] == 500
    body = json.loads(result["body"])
    assert "erro" in body
    assert "InternalServerError" not in body["erro"]
    mock_sqs_client.send_message.assert_not_called()


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_falha_sqs_nao_propaga_erro_ao_cliente(mock_get_dynamo, mock_get_sqs):
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=MagicMock()))
    mock_sqs_client = MagicMock()
    mock_sqs_client.send_message.side_effect = Exception("SQS unavailable")
    mock_get_sqs.return_value = mock_sqs_client

    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": "REQ-101", "aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )
    assert result["statusCode"] == 201


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_excecao_inesperada_retorna_500(mock_get_dynamo, mock_get_sqs):
    mock_table = MagicMock()
    mock_table.put_item.side_effect = RuntimeError("Completely unexpected")
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=mock_table))
    mock_get_sqs.return_value = MagicMock()

    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": "REQ-102", "aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )

    assert result["statusCode"] == 500
    body = json.loads(result["body"])
    assert "Completely unexpected" not in body["erro"]
