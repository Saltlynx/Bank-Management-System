"""Create demo data for development. Never run this on a real system."""

import sys
from datetime import date
from decimal import Decimal

from app.core.database import SessionLocal
from app.core.enums import AccountType, KYCStatus, Role
from app.modules.accounts.schemas import AccountCreate
from app.modules.accounts.service import AccountService
from app.modules.customers.schemas import CustomerCreate
from app.modules.customers.service import CustomerService
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.modules.transactions.service import TransactionService
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService

DEMO_PASSWORD = "Demo12345!"
TELLER_EMAIL = "demo.teller@bank.com"
MANAGER_EMAIL = "demo.manager@bank.com"

# (first name, last name, email, national ID, phone)
DEMO_CUSTOMERS = [
    ("Abebe", "Kebede", "demo.abebe@bank.com", "ET9000001", "+251911000001"),
    ("Hana", "Tesfaye", "demo.hana@bank.com", "ET9000002", "+251911000002"),
]


def make_user(users: UserService, email: str, name: str, role: Role) -> User:
    data = UserCreate(email=email, full_name=name, password=DEMO_PASSWORD, role=role)
    return users.create_user(data)


def main() -> None:
    answer = input("Create demo data in the development database? (yes/no): ")
    if answer.strip().lower() != "yes":
        print("Cancelled.")
        sys.exit(0)

    with SessionLocal() as db:
        users = UserService(db)
        if users.get_user_by_email(TELLER_EMAIL):
            print("Demo data already exists. Nothing to do.")
            return

        teller = make_user(users, TELLER_EMAIL, "Demo Teller", Role.TELLER)
        manager = make_user(users, MANAGER_EMAIL, "Demo Manager", Role.MANAGER)

        customers = CustomerService(db)
        accounts = AccountService(db)
        opened = []

        for first, last, email, national_id, phone in DEMO_CUSTOMERS:
            login = make_user(users, email, f"{first} {last}", Role.CUSTOMER)
            customer = customers.create_customer(
                CustomerCreate(
                    user_id=login.id,
                    first_name=first,
                    last_name=last,
                    date_of_birth=date(1990, 1, 15),
                    national_id=national_id,
                    phone=phone,
                    address="Bole, Addis Ababa",
                )
            )
            customers.set_kyc_status(
                customer.id, KYCStatus.VERIFIED, acting_user=manager
            )
            opened.append(
                accounts.open_account(
                    AccountCreate(
                        customer_id=customer.id, account_type=AccountType.SAVINGS
                    )
                )
            )

        first_account, second_account = opened
        transactions = TransactionService(db)
        transactions.deposit(
            CashOperation(
                account_id=first_account.id,
                amount=Decimal("1000.00"),
                description="Opening deposit",
            ),
            teller,
        )
        transactions.transfer(
            TransferCreate(
                source_account_id=first_account.id,
                destination_account_id=second_account.id,
                amount=Decimal("250.00"),
                description="Rent share",
            ),
            teller,
        )
        transactions.withdraw(
            CashOperation(account_id=first_account.id, amount=Decimal("50.00")),
            teller,
        )

        print("Demo data created. Every demo user has the password:", DEMO_PASSWORD)
        print(f"  teller:   {TELLER_EMAIL}")
        print(f"  manager:  {MANAGER_EMAIL}")
        for _, _, email, _, _ in DEMO_CUSTOMERS:
            print(f"  customer: {email}")
        print(f"Abebe's account: {first_account.account_number} (balance 700.00)")
        print(f"Hana's account:  {second_account.account_number} (balance 250.00)")


if __name__ == "__main__":
    main()
