from app.core.enums import Role
from app.core.permissions import ROLE_PERMISSIONS, Permission, has_permission


def test_every_role_has_a_permission_set() -> None:
    assert set(ROLE_PERMISSIONS) == set(Role)


def test_customer_has_no_staff_permissions() -> None:
    assert ROLE_PERMISSIONS[Role.CUSTOMER] == frozenset()


def test_teller_can_deposit_but_not_verify_kyc() -> None:
    assert has_permission(Role.TELLER, Permission.DEPOSIT)
    assert not has_permission(Role.TELLER, Permission.VERIFY_KYC)


def test_manager_has_everything_a_teller_has_plus_more() -> None:
    assert ROLE_PERMISSIONS[Role.TELLER] < ROLE_PERMISSIONS[Role.MANAGER]
    assert has_permission(Role.MANAGER, Permission.VERIFY_KYC)
    assert not has_permission(Role.MANAGER, Permission.MANAGE_USERS)


def test_admin_has_every_permission() -> None:
    assert all(has_permission(Role.ADMIN, p) for p in Permission)
