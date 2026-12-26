from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    TELLER = "teller"
    CUSTOMER = "customer"


class KYCStatus(StrEnum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    REJECTED = "rejected"


class AccountType(StrEnum):
    SAVINGS = "savings"
    CHECKING = "checking"


class AccountStatus(StrEnum):
    ACTIVE = "active"
    FROZEN = "frozen"
    CLOSED = "closed"


class TransactionType(StrEnum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER = "transfer"


class TransactionStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REVERSED = "reversed"


class EntryType(StrEnum):
    """Side of a double-entry ledger line."""

    DEBIT = "debit"
    CREDIT = "credit"


class SystemAccount(StrEnum):
    """Bank-owned accounts that appear in the ledger but have no customer."""

    CASH = "cash"


class AuditAction(StrEnum):
    LOGIN_SUCCESS = "auth.login_success"
    LOGIN_FAILED = "auth.login_failed"
    USER_UPDATED = "user.updated"
    KYC_CHANGED = "customer.kyc_changed"
    ACCOUNT_STATUS_CHANGED = "account.status_changed"
    DEPOSIT = "transaction.deposit"
    WITHDRAWAL = "transaction.withdrawal"
    TRANSFER = "transaction.transfer"
    PASSWORD_CHANGED = "auth.password_changed"
    LOGOUT = "auth.logout"
    LOGOUT_ALL = "auth.logout_all"
    ACCOUNT_LOCKED = "auth.account_locked"
    ACCOUNT_UNLOCKED = "user.unlocked"
    REFRESH_REUSE = "auth.refresh_reuse_detected"
    PASSWORD_RESET_REQUESTED = "auth.password_reset_requested"
    PASSWORD_RESET = "auth.password_reset"
    ACTIVATION_SENT = "auth.activation_sent"
    ACCOUNT_ACTIVATED = "auth.account_activated"
    STEP_UP_REQUESTED = "transaction.step_up_requested"


class NotificationType(StrEnum):
    SYSTEM = "system"
    KYC_SUBMITTED = "kyc.submitted"
    KYC_APPROVED = "kyc.approved"
    KYC_REJECTED = "kyc.rejected"
    MONEY_IN = "money.in"
    MONEY_OUT = "money.out"


class OtpPurpose(StrEnum):
    PASSWORD_RESET = "password_reset"
    ACTIVATION = "activation"
    STEP_UP = "step_up"
