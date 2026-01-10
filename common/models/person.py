from rococo.models import Person as BasePerson
from typing import ClassVar, Optional


class Person(BasePerson):
    use_type_checking: ClassVar[bool] = True

    # 2FA fields
    totp_secret: Optional[str] = None
    totp_enabled: bool = False
    backup_codes_hash: Optional[str] = None

    @property
    def has_2fa_enabled(self) -> bool:
        """Check if 2FA is enabled for this person."""
        return self.totp_enabled and self.totp_secret is not None

    @property
    def has_backup_codes(self) -> bool:
        """Check if backup codes exist for this person."""
        return self.backup_codes_hash is not None and self.backup_codes_hash != ""
