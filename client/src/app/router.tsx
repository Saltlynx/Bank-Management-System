import { Navigate, createBrowserRouter } from "react-router-dom";

import TransactionsPage from "../features/transactions/pages/TransactionsPage";
import TransferPage from "../features/transactions/pages/TransferPage";

import { AppLayout } from "../components/layout/AppLayout";
import AccountsPage from "../features/accounts/pages/AccountsPage";
import { ProtectedRoute } from "../features/auth/components/ProtectedRoute";
import LoginPage from "../features/auth/pages/LoginPage";
import DashboardPage from "../features/dashboard/pages/DashboardPage";

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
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
        ],
      },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
