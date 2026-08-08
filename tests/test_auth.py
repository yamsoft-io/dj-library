from dj_library.application.use_cases.auth import hash_password, verify_password


def test_bcrypt_password_hashing():
    hashed = hash_password("test-password-123", "legacy-salt")
    assert hashed.startswith("$2b$")
    assert verify_password("test-password-123", "legacy-salt", hashed)
    assert not verify_password("wrong-password", "legacy-salt", hashed)


def test_legacy_sha256_password_still_verifies():
    import hashlib

    legacy = hashlib.sha256("legacy-salt:old-password".encode()).hexdigest()
    assert verify_password("old-password", "legacy-salt", legacy)
