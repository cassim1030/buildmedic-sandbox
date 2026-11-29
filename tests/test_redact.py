from buildmedic.redact import redact

def test_redacts_token_and_canary():
    x=redact('token=abc123 AGW-CANARY-D4PU')
    assert 'abc123' not in x and 'D4PU' not in x
