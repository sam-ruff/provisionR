"""Unit tests for password hasher."""

from provisionR.utils import PasswordHasher


class TestPasswordHasher:
    """Tests for the PasswordHasher class."""

    def test_hash_sha512_format(self):
        """Test that hash_sha512 returns a properly formatted SHA-512 hash."""
        hasher = PasswordHasher()
        password = "test-password-123"

        hashed = hasher.hash_sha512(password)

        # SHA-512 hashes start with $6$
        assert hashed.startswith("$6$")

        # Hash should be fairly long
        assert len(hashed) > 50

    def test_hash_sha512_different_salts(self):
        """Test that the same password produces different hashes (different salts)."""
        hasher = PasswordHasher()
        password = "same-password"

        hash1 = hasher.hash_sha512(password)
        hash2 = hasher.hash_sha512(password)

        # Hashes should be different due to different salts
        assert hash1 != hash2

        # But both should be valid SHA-512 hashes
        assert hash1.startswith("$6$")
        assert hash2.startswith("$6$")

    def test_hash_sha512_different_passwords(self):
        """Test that different passwords produce different hashes."""
        hasher = PasswordHasher()

        hash1 = hasher.hash_sha512("password1")
        hash2 = hasher.hash_sha512("password2")

        assert hash1 != hash2
        assert hash1.startswith("$6$")
        assert hash2.startswith("$6$")

    def test_hash_sha512_with_special_characters(self):
        """Test hashing passwords with special characters."""
        hasher = PasswordHasher()
        password = "p@ssw0rd!#$%^&*()"

        hashed = hasher.hash_sha512(password)

        assert hashed.startswith("$6$")
        assert len(hashed) > 50

    def test_hash_sha512_verifies_and_keeps_kickstart_format(self):
        """Hashes verify and keep the implicit-rounds $6$salt$digest crypt(3) form."""
        from passlib.hash import sha512_crypt

        hashed = PasswordHasher.hash_sha512("kickstart-root")

        assert sha512_crypt.verify("kickstart-root", hashed)
        assert not sha512_crypt.verify("wrong-password", hashed)
        _, scheme, salt, digest = hashed.split("$")
        assert scheme == "6"
        assert len(salt) == 16
        assert len(digest) == 86

    def test_sha512_crypt_matches_glibc_reference_vector(self):
        """The passlib backend still produces the glibc crypt(3) SHA-512 reference hash."""
        from passlib.hash import sha512_crypt

        hashed = sha512_crypt.using(salt="saltstring", rounds=5000).hash("Hello world!")

        assert hashed == (
            "$6$saltstring$svn8UoSVapNtMuq1ukKS4tPQd8iKwSMHWjl/O817G3uBnIFNjnQJuesI68u4"
            "OTLiBFdcbYEdFCoEOfaS35inz1"
        )
