import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { LoadingScreen } from '@/shared/components/feedback/Loader'

interface ProtectedRouteProps {
  requiredPermission?: string
  requiredRole?: string
  fallbackPath?: string
}

export function ProtectedRoute({
  requiredPermission,
  requiredRole,
  fallbackPath = '/dashboard',
}: ProtectedRouteProps) {
  const { user, isLoading, isInitialized, hasPermission, hasRole } = useAuth()
  const location = useLocation()

  if (isLoading || !isInitialized) {
    return <LoadingScreen size="lg" text="Verificando permisos..." />
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname + location.search }}
      />
    )
  }

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return <Navigate to={fallbackPath} replace />
  }

  if (requiredRole && !hasRole(requiredRole)) {
    return <Navigate to={fallbackPath} replace />
  }

  return <Outlet />
}

export function PublicRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading, isInitialized } = useAuth()

  if (isLoading || !isInitialized) {
    return <LoadingScreen size="lg" />
  }

  if (user) {
    return <Navigate to="/dashboard" replace />
  }

  return <>{children}</>
}

export function RoleBasedRoute({
  roles,
  children,
  fallbackPath = '/dashboard',
}: {
  roles: string[]
  children: React.ReactNode
  fallbackPath?: string
}) {
  const { user, isLoading, isInitialized, hasRole } = useAuth()

  if (isLoading || !isInitialized) {
    return <LoadingScreen size="lg" />
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  const hasRequiredRole = roles.some((role) => hasRole(role))

  if (!hasRequiredRole) {
    return <Navigate to={fallbackPath} replace />
  }

  return <>{children}</>
}