import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './features/auth/hooks/useAuth'
import { MainLayout } from './app/layout/MainLayout'
import { AuthLayout } from './app/layout/AuthLayout'

import { LoginPage } from './features/auth/pages/LoginPage'
import { RegisterPage } from './features/auth/pages/RegisterPage'
import { ForgotPasswordPage } from './features/auth/pages/ForgotPasswordPage'

import { DashboardPage } from './features/reports/pages/DashboardPage'
import { ProductsListPage } from './features/products/pages/ProductsListPage'
import { ProductDetailPage } from './features/products/pages/ProductDetailPage'
import { CategoriesPage } from './features/products/pages/CategoriesPage'
import { StockMovementsPage } from './features/products/pages/StockMovementsPage'

import { PosPage } from './features/sales/pages/PosPage'
import { SalesHistoryPage } from './features/sales/pages/SalesHistoryPage'
import { SaleDetailPage } from './features/sales/pages/SaleDetailPage'
import { ReturnsPage } from './features/sales/pages/ReturnsPage'

import { SuppliersPage } from './features/purchases/pages/SuppliersPage'
import { PurchaseOrdersPage } from './features/purchases/pages/PurchaseOrdersPage'
import { ReceivePurchasePage } from './features/purchases/pages/ReceivePurchasePage'
import { PurchaseDetailPage } from './features/purchases/pages/PurchaseDetailPage'

import { SalesReportPage } from './features/reports/pages/SalesReportPage'
import { StockReportPage } from './features/reports/pages/StockReportPage'
import { ProfitReportPage } from './features/reports/pages/ProfitReportPage'
import { CustomReportPage } from './features/reports/pages/CustomReportPage'

import { UsersPage } from './features/users/pages/UsersPage'
import { RolesPage } from './features/users/pages/RolesPage'
import { ProfilePage } from './features/users/pages/ProfilePage'

import { SettingsPage } from './features/settings/pages/SettingsPage'

import { LoadingScreen } from './shared/components/feedback/Loader'

function ProtectedRoute({ children, requiredPermission }: { children: React.ReactNode; requiredPermission?: string }) {
  const { user, isLoading, hasPermission } = useAuth()

  if (isLoading) {
    return <LoadingScreen size="lg" text="Verificando sesión..." />
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: window.location.pathname }} />
  }

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return <Navigate to="/dashboard" replace />
  }

  return <>{children}</>
}

function PublicRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth()

  if (isLoading) {
    return <LoadingScreen size="lg" />
  }

  if (user) {
    return <Navigate to="/dashboard" replace />
  }

  return <>{children}</>
}

export default function App() {
  return (
    <Routes>
      {/* Rutas públicas (auth) */}
      <Route element={<AuthLayout />}>
        <Route
          path="/login"
          element={
            <PublicRoute>
              <LoginPage />
            </PublicRoute>
          }
        />
        <Route
          path="/register"
          element={
            <PublicRoute>
              <RegisterPage />
            </PublicRoute>
          }
        />
        <Route
          path="/forgot-password"
          element={
            <PublicRoute>
              <ForgotPasswordPage />
            </PublicRoute>
          }
        />
      </Route>

      {/* Rutas protegidas (app principal) */}
      <Route element={<MainLayout />}>
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute requiredPermission="dashboard:read">
              <DashboardPage />
            </ProtectedRoute>
          }
        />

        {/* Productos */}
        <Route
          path="/products"
          element={
            <ProtectedRoute requiredPermission="products:read">
              <ProductsListPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/products/:id"
          element={
            <ProtectedRoute requiredPermission="products:read">
              <ProductDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/categories"
          element={
            <ProtectedRoute requiredPermission="categories:read">
              <CategoriesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/stock/movements"
          element={
            <ProtectedRoute requiredPermission="stock:read">
              <StockMovementsPage />
            </ProtectedRoute>
          }
        />

        {/* Ventas / POS */}
        <Route
          path="/pos"
          element={
            <ProtectedRoute requiredPermission="sales:create">
              <PosPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/sales"
          element={
            <ProtectedRoute requiredPermission="sales:read">
              <SalesHistoryPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/sales/:id"
          element={
            <ProtectedRoute requiredPermission="sales:read">
              <SaleDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/returns"
          element={
            <ProtectedRoute requiredPermission="returns:read">
              <ReturnsPage />
            </ProtectedRoute>
          }
        />

        {/* Compras / Proveedores */}
        <Route
          path="/suppliers"
          element={
            <ProtectedRoute requiredPermission="suppliers:read">
              <SuppliersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/purchases"
          element={
            <ProtectedRoute requiredPermission="purchases:read">
              <PurchaseOrdersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/purchases/:id/receive"
          element={
            <ProtectedRoute requiredPermission="purchases:write">
              <ReceivePurchasePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/purchases/:id"
          element={
            <ProtectedRoute requiredPermission="purchases:read">
              <PurchaseDetailPage />
            </ProtectedRoute>
          }
        />

        {/* Reportes */}
        <Route
          path="/reports/sales"
          element={
            <ProtectedRoute requiredPermission="reports:sales">
              <SalesReportPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/reports/stock"
          element={
            <ProtectedRoute requiredPermission="reports:stock">
              <StockReportPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/reports/profit"
          element={
            <ProtectedRoute requiredPermission="reports:profit">
              <ProfitReportPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/reports/custom"
          element={
            <ProtectedRoute requiredPermission="reports:custom">
              <CustomReportPage />
            </ProtectedRoute>
          }
        />

        {/* Usuarios */}
        <Route
          path="/users"
          element={
            <ProtectedRoute requiredPermission="users:read">
              <UsersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/roles"
          element={
            <ProtectedRoute requiredPermission="roles:read">
              <RolesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />

        {/* Configuración */}
        <Route
          path="/settings"
          element={
            <ProtectedRoute requiredPermission="settings:read">
              <SettingsPage />
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Redirects */}
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}