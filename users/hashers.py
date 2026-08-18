from django.contrib.auth.hashers import BasePasswordHasher


class PlainBcryptPasswordHasher(BasePasswordHasher):
    """bcrypt hasher compatible with legacy Flask hashes ($2b$...).

    Stored format: bcrypt_legacy$$2b$12$... (Django-recognizable prefix).
    verify() also accepts raw legacy $2b$ hashes copied from the old DB.
    """

    algorithm = "bcrypt_legacy"
    library = "bcrypt"

    def encode(self, password, salt=None):
        import bcrypt
        raw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        return f"{self.algorithm}${raw}"

    def verify(self, password, encoded):
        import bcrypt
        raw = encoded
        if raw.startswith(self.algorithm + "$"):
            raw = raw.split("$", 1)[1]
        try:
            return bcrypt.checkpw(password.encode("utf-8"), raw.encode("utf-8"))
        except ValueError:
            return False

    def safe_summary(self, encoded):
        return {"algorithm": self.algorithm, "hash": encoded[:40]}
