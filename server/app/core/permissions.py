from enum import StrEnum

from app.core.enums import Role


class Permission(StrEnum):
    MANAGE_USERS = "manage_users"
    MANAGE_CUSTOMERS = "manage_customers"
    VERIFY_KYC = "verify_kyc"
    OPEN_ACCOUNT = "open_account"
    MANAGE_ACCOUNT_STATUS = "manage_account_status"
    VIEW_ALL_ACCOUNTS = "view_all_accounts"
    DEPOSIT = "deposit"
    WITHDRAW = "withdraw"
    VIEW_AUDIT_LOG = "view_audit_log"


_TELLER = frozenset(
    {
        Permission.MANAGE_CUSTOMERS,
        Permission.OPEN_ACCOUNT,
        Permission.VIEW_ALL_ACCOUNTS,
        Permission.DEPOSIT,
        Permission.WITHDRAW,
    }
)

_MANAGER = _TELLER | {Permission.VERIFY_KYC, Permission.MANAGE_ACCOUNT_STATUS}

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    # Customers have no staff permissions. They act only on their own data,
    # and that is checked by ownership rules in the services.
    Role.CUSTOMER: frozenset(),
    Role.TELLER: _TELLER,
    Role.MANAGER: _MANAGER,
    Role.ADMIN: frozenset(Permission),  # admin can do everything
}


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())
