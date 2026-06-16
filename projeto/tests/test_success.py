import json
from unittest.mock import MagicMock, patch

from conftest import make_event


def _mocks():
    mock_table = MagicMock()
    mock_dynamo = MagicMock()
    mock_dynamo.Table.return_value = mock_table
    mock_sqs = MagicMock()
    return mock_table, mock_dynamo, mock_sqs


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_matricula_criada_com_sucesso(mock_get_dynamo, mock_get_sqs):
    mock_table = MagicMock()
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=mock_table))
    mock_sqs_client = MagicMock()
    mock_get_sqs.return_value = mock_sqs_client

    import lambda_function
    event = make_event({
        "request_id": "REQ-001",
        "aluno_id": "ALUNO-123",
        "disciplina_id": "DISC-456",
    })
    result = lambda_function.lambda_handler(event, {})

    assert result["statusCode"] == 201
    body = json.loads(result["body"])
    assert body["request_id"] == "REQ-001"
    assert "mensagem" in body

    mock_table.put_item.assert_called_once()
    mock_sqs_client.send_message.assert_called_once()

    item = mock_table.put_item.call_args[1]["Item"]
    assert item["request_id"] == "REQ-001"
    assert item["aluno_id"] == "ALUNO-123"
    assert item["disciplina_id"] == "DISC-456"
    assert "timestamp" in item


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_evento_sqs_contem_campos_corretos(mock_get_dynamo, mock_get_sqs):
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=MagicMock()))
    mock_sqs_client = MagicMock()
    mock_get_sqs.return_value = mock_sqs_client

    import lambda_function
    event = make_event({
        "request_id": "REQ-010",
        "aluno_id": "ALUNO-999",
        "disciplina_id": "DISC-001",
    })
    lambda_function.lambda_handler(event, {})

    msg = json.loads(mock_sqs_client.send_message.call_args[1]["MessageBody"])
    assert msg["request_id"] == "REQ-010"
    assert msg["aluno_id"] == "ALUNO-999"
    assert msg["disciplina_id"] == "DISC-001"
    assert msg["evento"] == "MATRICULA_CRIADA"


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_response_contem_headers_json(mock_get_dynamo, mock_get_sqs):
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=MagicMock()))
    mock_get_sqs.return_value = MagicMock()

    import lambda_function
    event = make_event({
        "request_id": "REQ-020",
        "aluno_id": "ALUNO-001",
        "disciplina_id": "DISC-001",
    })
    result = lambda_function.lambda_handler(event, {})
    assert result["headers"]["Content-Type"] == "application/json"
