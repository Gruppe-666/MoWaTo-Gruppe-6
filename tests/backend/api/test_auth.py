from src.backend.api.auth import is_key_valid, key_from_header

KEY = "test-key-0123456789"


def test_key_is_read_from_bearer_header():
    assert key_from_header(f"Bearer {KEY}") == KEY


def test_without_header_there_is_no_key():
    assert key_from_header(None) is None


def test_header_without_bearer_gives_no_key():
    assert key_from_header(KEY) is None


def test_bearer_without_key_gives_no_key():
    assert key_from_header("Bearer    ") is None


def test_correct_key_is_valid():
    assert is_key_valid(f"Bearer {KEY}", KEY)


def test_wrong_key_is_invalid():
    assert not is_key_valid("Bearer wrong", KEY)


def test_almost_correct_key_is_invalid():
    assert not is_key_valid(f"Bearer {KEY}x", KEY)


def test_missing_header_is_invalid():
    assert not is_key_valid(None, KEY)


def test_umlauts_in_key_do_not_crash():
    # compare_digest compares bytes; umlauts must be encoded first.
    assert not is_key_valid("Bearer schlüssel", KEY)
