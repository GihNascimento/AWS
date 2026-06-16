import json
from unittest.mock import MagicMock, patch

from botocore.exceptions import ClientError

from conftest import make_event


def make_conditional_check_error():
    return ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException", "Message": ""}},
        "PutItem",
    )


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_requisicao_duplicada_retorna_409(mock_get_dynamo, mock_get_sqs):
    mock_table = MagicMock()
    mock_table.put_item.side_effect = make_conditional_check_error()
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=mock_table))
    mock_get_sqs.return_value = MagicMock()

    import lambda_function
    event = make_event({
        "request_id": "REQ-001",
        "aluno_id": "ALUNO-123",
        "disciplina_id": "DISC-456",
    })
    result = lambda_function.lambda_handler(event, {})

    assert result["statusCode"] == 409
    body = json.loads(result["body"])
    assert "erro" in body


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_evento_nao_publicado_em_duplicata(mock_get_dynamo, mock_get_sqs):
    mock_table = MagicMock()
    mock_table.put_item.side_effect = make_conditional_check_error()
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=mock_table))
    mock_sqs_client = MagicMock()
    mock_get_sqs.return_value = mock_sqs_client

    import lambda_function
    event = make_event({
        "request_id": "REQ-001",
        "aluno_id": "ALUNO-123",
        "disciplina_id": "DISC-456",
    })
    lambda_function.lambda_handler(event, {})

    mock_sqs_client.send_message.assert_not_called()
