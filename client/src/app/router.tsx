import { Navigate, createBrowserRouter } from "react-router-dom";

import CustomerDetailPage from "../features/customers/pages/CustomerDetailPage";
import CustomersPage from "../features/customers/pages/CustomersPage";
import NewCustomerPage from "../features/customers/pages/NewCustomerPage";

import TransactionsPage from "../features/transactions/pages/TransactionsPage";
import TransferPage from "../features/transactions/pages/TransferPage";

import { StaffRoute } from "../features/auth/components/StaffRoute";
import StatementPage from "../features/reports/pages/StatementPage";
import CashPage from "../features/transactions/pages/CashPage";

import { AppLayout } from "../components/layout/AppLayout";
import AccountsPage from "../features/accounts/pages/AccountsPage";
import { ProtectedRoute } from "../features/auth/components/ProtectedRoute";
import LoginPage from "../features/auth/pages/LoginPage";
import DashboardPage from "../features/dashboard/pages/DashboardPage";

import SecurityCenterPage from "../features/security/pages/SecurityCenterPage";
import NotificationsPage from "../features/notifications/pages/NotificationsPage";

import ForgotPasswordPage from "../features/auth/pages/ForgotPasswordPage";
import ResetPasswordPage from "../features/auth/pages/ResetPasswordPage";

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  { path: "/forgot-password", element: <ForgotPasswordPage /> },
  { path: "/reset-password", element: <ResetPasswordPage /> },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: "/", element: <DashboardPage /> },
          { path: "/accounts", element: <AccountsPage /> },
          { path: "/accounts", element: <AccountsPage /> },
          { path: "/transfer", element: <TransferPage /> },
          { path: "/transactions", element: <TransactionsPage /> },
          { path: "/statement", element: <StatementPage /> },
          { path: "/security", element: <SecurityCenterPage /> },
          { path: "/notifications", element: <NotificationsPage /> },
          {
            element: <StaffRoute />,
            children: [
              { path: "/cash", element: <CashPage /> },
              { path: "/customers", element: <CustomersPage /> },
              { path: "/customers/new", element: <NewCustomerPage /> },
              { path: "/customers/:id", element: <CustomerDetailPage /> },
            ],
          },
        ],
      },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
