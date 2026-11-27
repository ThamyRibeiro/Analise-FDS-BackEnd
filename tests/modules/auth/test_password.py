from app.modules.auth.password import PasswordService


def test_hashes_and_verifies_password_with_argon2id() -> None:
    service = PasswordService()

    password_hash = service.hash("abc123")

    assert password_hash.startswith("$argon2id$")
    assert password_hash != "abc123"
    assert service.verify("abc123", password_hash) is True
    assert service.verify("wrong", password_hash) is False


def test_dummy_verification_does_not_raise() -> None:
    PasswordService().verify_dummy("any-password")
