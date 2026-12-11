from src.backend.app import app


def test_status_antwortet_mit_ok():
    client = app.test_client()
    antwort = client.get('/status')

    assert antwort.status_code == 200
    assert antwort.get_json()['status'] == 'OK'

