"""Adaptador criptográfico de contraseñas basado en bcrypt."""

import bcrypt

from fincas_backend.domain.value_objects import HashedPassword, PlainPassword


class BcryptPasswordHasherAdapter:
    """Implementación de PasswordHasherPort mediante el algoritmo bcrypt."""

    def __init__(self, rounds: int = 12) -> None:
        """Inicializar el adaptador validando el factor de costo de bcrypt."""
        if isinstance(rounds, bool) or not isinstance(rounds, int) or not (4 <= rounds <= 31):
            raise ValueError("El factor de costo (rounds) de bcrypt debe estar entre 4 y 31.")
        self._rounds = rounds

    def hash(self, plain_password: PlainPassword) -> HashedPassword:
        """Generar un hash bcrypt seguro a partir de una contraseña en texto plano."""
        salt = bcrypt.gensalt(rounds=self._rounds)
        hashed = bcrypt.hashpw(plain_password.value.encode("utf-8"), salt)
        return HashedPassword(hashed.decode("utf-8"))

    def verify(self, plain_password: PlainPassword, hashed_password: HashedPassword) -> bool:
        """Verificar una contraseña en texto plano contra un hash bcrypt almacenado."""
        try:
            return bcrypt.checkpw(
                plain_password.value.encode("utf-8"),
                hashed_password.value.encode("utf-8"),
            )
        except (ValueError, TypeError):
            # Un hash malformado o incompatible no debe propagar errores internos.
            return False
