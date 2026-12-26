import { Navigate, createBrowserRouter } from "react-router-dom";

import { AppLayout } from "../components/layout/AppLayout";

import { ProtectedRoute } from "../features/auth/components/ProtectedRoute";
import { StaffRoute } from "../features/auth/components/StaffRoute";
import ActivatePage from "../features/auth/pages/ActivatePage";
import ForgotPasswordPage from "../features/auth/pages/ForgotPasswordPage";
import LoginPage from "../features/auth/pages/LoginPage";
import ResetPasswordPage from "../features/auth/pages/ResetPasswordPage";

import AccountsPage from "../features/accounts/pages/AccountsPage";
import CustomerDetailPage from "../features/customers/pages/CustomerDetailPage";
import CustomersPage from "../features/customers/pages/CustomersPage";
import NewCustomerPage from "../features/customers/pages/NewCustomerPage";
import DashboardPage from "../features/dashboard/pages/DashboardPage";
import NotificationsPage from "../features/notifications/pages/NotificationsPage";
import StatementPage from "../features/reports/pages/StatementPage";
import SecurityCenterPage from "../features/security/pages/SecurityCenterPage";
import CashPage from "../features/transactions/pages/CashPage";
import TransactionsPage from "../features/transactions/pages/TransactionsPage";
import TransferPage from "../features/transactions/pages/TransferPage";

export const router = createBrowserRouter([
  // Public routes: users can access these without logging in.
  { path: "/login", element: <LoginPage /> },
  { path: "/activate", element: <ActivatePage /> },
  { path: "/forgot-password", element: <ForgotPasswordPage /> },
  { path: "/reset-password", element: <ResetPasswordPage /> },

  // Protected routes: users must be authenticated.
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: "/", element: <DashboardPage /> },
          { path: "/accounts", element: <AccountsPage /> },
          { path: "/transfer", element: <TransferPage /> },
          { path: "/transactions", element: <TransactionsPage /> },
          { path: "/statement", element: <StatementPage /> },
          { path: "/security", element: <SecurityCenterPage /> },
          { path: "/notifications", element: <NotificationsPage /> },

          // Staff-only routes.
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

