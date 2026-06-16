import json
from unittest.mock import MagicMock, patch

from conftest import make_event, make_event_raw


def _no_aws(mock_get_dynamo, mock_get_sqs):
    mock_get_dynamo.return_value = MagicMock()
    mock_get_sqs.return_value = MagicMock()


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_campo_disciplina_id_ausente(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": "REQ-002", "aluno_id": "ALUNO-123"}), {}
    )
    assert result["statusCode"] == 400
    mock_get_dynamo.return_value.Table.return_value.put_item.assert_not_called()
    mock_get_sqs.return_value.send_message.assert_not_called()


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_campo_aluno_id_ausente(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": "REQ-002", "disciplina_id": "DISC-456"}), {}
    )
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_campo_request_id_ausente(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_campo_nulo(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": None, "aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_campo_apenas_espacos(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": "   ", "aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_json_invalido(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(make_event_raw("isso nao e json}"), {})
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_corpo_vazio(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(make_event_raw(""), {})
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_corpo_ausente(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler({}, {})
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_tipo_incorreto_request_id(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({"request_id": 123, "aluno_id": "ALUNO-123", "disciplina_id": "DISC-456"}), {}
    )
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_string_muito_longa(mock_get_dynamo, mock_get_sqs):
    _no_aws(mock_get_dynamo, mock_get_sqs)
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({
            "request_id": "A" * 101,
            "aluno_id": "ALUNO-123",
            "disciplina_id": "DISC-456",
        }), {}
    )
    assert result["statusCode"] == 400


@patch("lambda_function._get_sqs")
@patch("lambda_function._get_dynamodb")
def test_caracteres_especiais_sao_aceitos(mock_get_dynamo, mock_get_sqs):
    mock_get_dynamo.return_value = MagicMock(Table=MagicMock(return_value=MagicMock()))
    mock_get_sqs.return_value = MagicMock()
    import lambda_function
    result = lambda_function.lambda_handler(
        make_event({
            "request_id": "REQ-AC-001",
            "aluno_id": "ALUNO-Joao",
            "disciplina_id": "DISC-456",
        }), {}
    )
    assert result["statusCode"] == 201
