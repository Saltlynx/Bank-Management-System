Bank Management System
[![Backend CI](https://github.com/Saltlynx/bank-management-system/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/Saltlynx/bank-management-system/actions/workflows/backend-ci.yml)
A full-stack Bank Management System developed as an educational project to explore modern software engineering, banking operations, database management, and application security.

    Disclaimer: This application is an educational banking simulation. All banking operations and financial transactions are simulated for learning and development purposes. It is not connected to real banking institutions or financial networks.

Key Features
Customer Banking Portal

    Authentication: Customer registration, login, and secure password management.
    Customer Profiles: Manage personal information and account details.
    Multiple Bank Accounts: Support different account types, including savings and current accounts.
    Account Management: View account information, balances, and account status.
    Deposits: Record deposits and update account balances.
    Withdrawals: Process withdrawals with sufficient-balance validation.
    Money Transfers: Transfer funds between eligible bank accounts.
    Transaction History: View and filter account transaction records.
    Account Statements: Access transaction summaries and account activity.
    Notifications: Receive important account and transaction updates.

Administrator Management Portal

    Administrator Authentication: Secure administrative access with role-based permissions.
    Customer Management: View and manage registered customers.
    Account Management: Create, monitor, and manage bank accounts.
    Account Status Control: Activate or deactivate accounts.
    Transaction Monitoring: Review banking transactions across the system.
    Financial Reports: Access banking statistics and transaction summaries.
    Audit Logs: Track important administrative activities.
    System Monitoring: Review relevant system and banking information.

Technology Stack
Layer 	Technologies
Frontend 	React, TypeScript, Vite
UI Styling 	Tailwind CSS
Backend 	Python, FastAPI
API Validation 	Pydantic
ORM 	SQLAlchemy
Database 	PostgreSQL
Database Migrations 	Alembic
Authentication 	JWT, Password Hashing
Authorization 	Role-Based Access Control (RBAC)
Testing 	Pytest
Python Environment 	uv
JavaScript Runtime 	Node.js, npm
Version Control 	Git, GitHub
Database Management 	DBeaver
API Testing 	Bruno
Containerization 	Docker, Docker Compose
Development Environment 	Visual Studio Code
Project Goals

    Develop a complete full-stack banking application.
    Understand modern frontend and backend architecture.
    Implement RESTful API communication.
    Practice relational database design and management.
    Implement customer and administrator management.
    Develop banking operations such as deposits, withdrawals, and transfers.
    Maintain accurate financial transaction records.
    Apply authentication and authorization.
    Implement secure database operations.
    Practice software testing and debugging.
    Apply professional version control workflows.
    Understand application deployment and containerization.

Architecture

The project follows a Modular Monolith Architecture, separating application responsibilities into organized and maintainable modules.
Main Application Components

    Frontend: React and TypeScript provide the user interface.
    Backend: FastAPI handles application logic, authentication, validation, and banking operations.
    Database: PostgreSQL stores application and financial information.
    API: RESTful endpoints enable communication between the frontend and backend.

Project Structure

Bank-Management-System/
│
├── server/              # Backend application
│
├── .gitignore
│
└── README.md

The backend and frontend will have their own internal structures as development progresses.
Main Application Modules
Module 	Responsibilities
Authentication 	Registration, login, and authentication
Users 	User information and role management
Customers 	Customer profile management
Accounts 	Account creation, management, and status
Transactions 	Deposits, withdrawals, and transfers
Ledger 	Financial debit and credit records
Notifications 	Account and transaction notifications
Audit 	Tracking important system activities
Reports 	Financial statistics and reports
Database Management

PostgreSQL is the primary relational database management system.

SQLAlchemy is used to interact with the database through Python models, while Alembic manages database schema changes.

Main database concepts include:

    Relational database design.
    Primary and foreign keys.
    Entity relationships.
    Database constraints.
    Data integrity.
    Transaction management.
    Database migrations.
    Indexing and query optimization.

REST API

The backend provides RESTful API endpoints for communication between the frontend and backend.

The API is organized around the application's main modules:

    Authentication API
    User and Customer API
    Account API
    Transaction API
    Ledger API
    Notification API
    Administration API
    Reporting API

FastAPI provides interactive API documentation during development through its built-in documentation interfaces.
Security and Financial Integrity

Security and financial data integrity are fundamental aspects of this project.
Application Security

    Secure password hashing.
    JWT-based authentication.
    Role-Based Access Control (RBAC).
    Server-side input validation.
    Protected API endpoints.
    Secure environment variable management.
    Appropriate error handling.
    Automated application testing.

Financial Integrity

    Atomic Transactions: Ensure financial operations complete fully or are rolled back.
    Double-Entry Ledger: Maintain corresponding debit and credit records for financial movements.
    Balance Validation: Prevent withdrawals and transfers exceeding available balances.
    Account Status Validation: Restrict operations on inactive accounts.
    Transaction References: Assign unique references to financial transactions.
    Idempotency: Protect against duplicate processing of transaction requests.
    Audit Logging: Maintain records of important financial and administrative activities.
    Database Constraints: Enforce data integrity at the database level.

Development Tools and Workflow

The project uses modern development tools and workflows.

    Visual Studio Code: Main development environment.
    Git and GitHub: Version control and source code management.
    uv: Python project and dependency management.
    DBeaver: PostgreSQL database management.
    Bruno: REST API testing.
    Docker: Application containerization.
    Docker Compose: Managing multiple application services.
    Pytest: Backend testing.

Development is organized into meaningful stages. Each completed component is tested and committed separately using Git.
Project Setup
1. Prerequisites

Install the following tools:

    Python
    uv
    Node.js and npm
    PostgreSQL
    Git
    Visual Studio Code

Docker, DBeaver, and Bruno are also part of the development toolset.
2. Backend Setup

The backend is developed using FastAPI and managed with uv.

Main setup activities:

    Initialize the Python project.
    Configure the virtual environment.
    Install backend dependencies.
    Configure environment variables.
    Establish the PostgreSQL connection.
    Configure SQLAlchemy.
    Initialize Alembic migrations.
    Start the FastAPI development server.

3. Frontend Setup

The frontend is developed using React, TypeScript, and Vite.

Main setup activities:

    Initialize the React project.
    Configure TypeScript.
    Install frontend dependencies.
    Configure Tailwind CSS.
    Configure backend API communication.
    Start the frontend development server.

4. Database Setup

PostgreSQL is used as the primary database.

Main setup activities:

    Install and configure PostgreSQL.
    Create the project database.
    Configure database credentials through environment variables.
    Connect the backend using SQLAlchemy.
    Apply database migrations using Alembic.
    Verify database connectivity.

Detailed installation and configuration instructions will be documented as development progresses.
Testing

Testing is an important part of the development process.

The project will include:

    Unit testing.
    API endpoint testing.
    Database operation testing.
    Authentication and authorization testing.
    Account management testing.
    Transaction validation testing.
    Financial integrity testing.
    Frontend component testing.

Pytest will be used for backend testing, while Bruno will help test REST API endpoints.
Project Status

Currently under development.

Development will follow a gradual implementation process:

    Project foundation and environment setup.
    Backend initialization and configuration.
    Database connection and migrations.
    Core application modules.
    Authentication and authorization.
    Banking operations and financial ledger.
    Frontend development and API integration.
    Testing and security improvements.
    Docker configuration and deployment preparation.

The README will be updated as major features are implemented and verified.

## License

MIT. See the [LICENSE](LICENSE) file.

## Documentation

See the [`docs/`](docs/) folder for the architecture, database design, user roles, and security notes.
