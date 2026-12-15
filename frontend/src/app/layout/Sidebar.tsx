import { NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '@/features/auth/hooks/useAuth'
import {
  LayoutDashboard,
  Package,
  ShoppingCart,
  Truck,
  Users,
  Settings,
  BarChart3,
  RotateCcw,
  Building2,
  Box,
  ListChecks,
  CreditCard,
  UserCog,
  Shield,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react'
import { cn } from '@/shared/utils/helpers'
import { useState } from 'react'
import { Button } from '@/shared/components/ui/Button'

interface NavItem {
  label: string
  href: string
  icon: React.ReactNode
  permission?: string
  badge?: string | number
  children?: NavItem[]
}

const navigation: NavItem[] = [
  {
    label: 'Dashboard',
    href: '/dashboard',
    icon: <LayoutDashboard className="h-5 w-5" />,
    permission: 'dashboard:read',
  },
  {
    label: 'Productos',
    href: '/products',
    icon: <Package className="h-5 w-5" />,
    permission: 'products:read',
    children: [
      { label: 'Lista de productos', href: '/products', icon: <Box className="h-4 w-4" />, permission: 'products:read' },
      { label: 'Categorías', href: '/categories', icon: <ListChecks className="h-4 w-4" />, permission: 'categories:read' },
      { label: 'Movimientos de stock', href: '/stock/movements', icon: <RotateCcw className="h-4 w-4" />, permission: 'stock:read' },
    ],
  },
  {
    label: 'Ventas (POS)',
    href: '/pos',
    icon: <ShoppingCart className="h-5 w-5" />,
    permission: 'sales:create',
    badge: 'F1',
  },
  {
    label: 'Historial Ventas',
    href: '/sales',
    icon: <CreditCard className="h-5 w-5" />,
    permission: 'sales:read',
  },
  {
    label: 'Devoluciones',
    href: '/returns',
    icon: <RotateCcw className="h-5 w-5" />,
    permission: 'returns:read',
  },
  {
    label: 'Compras',
    href: '/purchases',
    icon: <Truck className="h-5 w-5" />,
    permission: 'purchases:read',
    children: [
      { label: 'Proveedores', href: '/suppliers', icon: <Building2 className="h-4 w-4" />, permission: 'suppliers:read' },
      { label: 'Órdenes de compra', href: '/purchases', icon: <ListChecks className="h-4 w-4" />, permission: 'purchases:read' },
    ],
  },
  {
    label: 'Reportes',
    href: '/reports/sales',
    icon: <BarChart3 className="h-5 w-5" />,
    permission: 'reports:sales',
    children: [
      { label: 'Ventas', href: '/reports/sales', icon: <ShoppingCart className="h-4 w-4" />, permission: 'reports:sales' },
      { label: 'Stock', href: '/reports/stock', icon: <Package className="h-4 w-4" />, permission: 'reports:stock' },
      { label: 'Ganancias', href: '/reports/profit', icon: <BarChart3 className="h-4 w-4" />, permission: 'reports:profit' },
      { label: 'Personalizado', href: '/reports/custom', icon: <ListChecks className="h-4 w-4" />, permission: 'reports:custom' },
    ],
  },
  {
    label: 'Usuarios',
    href: '/users',
    icon: <Users className="h-5 w-5" />,
    permission: 'users:read',
    children: [
      { label: 'Usuarios', href: '/users', icon: <Users className="h-4 w-4" />, permission: 'users:read' },
      { label: 'Roles y permisos', href: '/roles', icon: <Shield className="h-4 w-4" />, permission: 'roles:read' },
    ],
  },
  {
    label: 'Configuración',
    href: '/settings',
    icon: <Settings className="h-5 w-5" />,
    permission: 'settings:read',
    children: [
      { label: 'Mi perfil', href: '/profile', icon: <UserCog className="h-4 w-4" /> },
      { label: 'Configuración general', href: '/settings', icon: <Settings className="h-4 w-4" />, permission: 'settings:read' },
    ],
  },
]

export function Sidebar() {
  const location = useLocation()
  const { hasPermission } = useAuth()
  const [collapsed, setCollapsed] = useState(false)
  const [openSubmenus, setOpenSubmenus] = useState<string[]>([])

  const filteredNavigation = navigation.filter((item) => !item.permission || hasPermission(item.permission))

  const toggleSubmenu = (href: string) => {
    setOpenSubmenus((prev) => (prev.includes(href) ? prev.filter((h) => h !== href) : [...prev, href]))
  }

  const isSubmenuOpen = (href: string) => openSubmenus.includes(href)

  const isActive = (href: string) => location.pathname === href || location.pathname.startsWith(href + '/')

  const hasActiveChild = (item: NavItem) => item.children?.some((child) => isActive(child.href))

  if (collapsed) {
    return (
      <aside
        className="fixed left-0 top-0 z-40 h-screen w-16 bg-sidebar border-r border-sidebar-border transition-all duration-300 flex flex-col"
        aria-label="Navegación principal (colapsada)"
      >
        <div className="flex h-16 items-center justify-center border-b border-sidebar-border">
          <span className="text-xl font-bold text-primary">W</span>
        </div>
        <nav className="flex-1 px-2 py-4 space-y-1 overflow-y-auto" aria-label="Menú principal">
          {filteredNavigation.map((item) => {
            const isItemActive = isActive(item.href) || hasActiveChild(item)
            const hasChildren = item.children && item.children.length > 0

            return (
              <div key={item.href} className="relative">
                {hasChildren ? (
                  <button
                    className={cn(
                      'relative flex items-center justify-center w-full h-10 rounded-lg transition-colors',
                      'text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-border',
                      isItemActive && 'text-primary bg-primary/10',
                      'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
                    )}
                    aria-expanded={isSubmenuOpen(item.href)}
                    aria-controls={`submenu-${item.href}`}
                    onClick={() => toggleSubmenu(item.href)}
                    title={item.label}
                  >
                    <span className="flex h-5 w-5 items-center justify-center">{item.icon}</span>
                    {item.badge && (
                      <span className="absolute -top-1 -right-1 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-primary-foreground text-xs font-medium">
                        {item.badge}
                      </span>
                    )}
                  </button>
                ) : (
                  <NavLink
                    to={item.href}
                    className={cn(
                      'relative flex items-center justify-center w-full h-10 rounded-lg transition-colors',
                      'text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-border',
                      isItemActive && 'text-primary bg-primary/10',
                      'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
                    )}
                    title={item.label}
                  >
                    <span className="flex h-5 w-5 items-center justify-center">{item.icon}</span>
                    {item.badge && (
                      <span className="absolute -top-1 -right-1 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-primary-foreground text-xs font-medium">
                        {item.badge}
                      </span>
                    )}
                  </NavLink>
                )}
                {hasChildren && isSubmenuOpen(item.href) && (
                  <div
                    id={`submenu-${item.href}`}
                    className="absolute left-full top-0 z-50 w-56 bg-popover border border-border rounded-md shadow-lg py-2 animate-fade-in"
                    role="menu"
                  >
                    {item.children
                      ?.filter((child) => !child.permission || hasPermission(child.permission))
                      .map((child) => (
                        <NavLink
                          key={child.href}
                          to={child.href}
                          className={cn(
                            'flex items-center gap-3 px-3 py-2 text-sm text-popover-foreground/80 hover:text-popover-foreground hover:bg-accent',
                            isActive(child.href) && 'text-primary bg-primary/10 font-medium'
                          )}
                          role="menuitem"
                        >
                          <span className="flex h-4 w-4 items-center justify-center">{child.icon}</span>
                          <span>{child.label}</span>
                        </NavLink>
                      ))}
                  </div>
                )}
              </div>
            )
          })}
        </nav>
        <div className="p-2 border-t border-sidebar-border">
          <Button
            variant="ghost"
            size="icon"
            className="w-full"
            onClick={() => setCollapsed(false)}
            aria-label="Expandir menú"
            title="Expandir menú"
          >
            <ChevronRight className="h-5 w-5" />
          </Button>
        </div>
      </aside>
    )
  }

  return (
    <aside
      className="fixed left-0 top-0 z-40 h-screen w-64 bg-sidebar border-r border-sidebar-border transition-all duration-300 flex flex-col"
      aria-label="Navegación principal"
    >
      <div className="flex h-16 items-center justify-between px-4 border-b border-sidebar-border">
        <span className="text-xl font-bold text-primary">Weaita</span>
        <Button
          variant="ghost"
          size="icon"
          className="lg:hidden"
          onClick={() => setCollapsed(true)}
          aria-label="Colapsar menú"
        >
          <X className="h-5 w-5" />
        </Button>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Menú principal">
        {filteredNavigation.map((item) => {
          const isItemActive = isActive(item.href) || hasActiveChild(item)
          const hasChildren = item.children && item.children.length > 0
          const visibleChildren = item.children?.filter((child) => !child.permission || hasPermission(child.permission))

          return (
            <div key={item.href} className="group">
              {hasChildren && visibleChildren && visibleChildren.length > 0 ? (
                <>
                  <button
                    className={cn(
                      'flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                      'text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-border',
                      isItemActive && 'text-primary bg-primary/10',
                      'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
                    )}
                    onClick={() => toggleSubmenu(item.href)}
                    aria-expanded={isSubmenuOpen(item.href)}
                    aria-controls={`submenu-${item.href}`}
                  >
                    <span className="flex h-5 w-5 items-center justify-center shrink-0">{item.icon}</span>
                    <span className="truncate flex-1">{item.label}</span>
                    {item.badge && (
                      <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-primary text-primary-foreground text-xs font-medium px-1.5">
                        {item.badge}
                      </span>
                    )}
                    <ChevronRight
                      className={cn(
                        'h-4 w-4 text-sidebar-foreground/50 transition-transform duration-200',
                        isSubmenuOpen(item.href) && 'rotate-90'
                      )}
                      aria-hidden="true"
                    />
                  </button>
                  <div
                    id={`submenu-${item.href}`}
                    role="menu"
                    className={cn(
                      'overflow-hidden transition-all duration-200 ease-in-out',
                      isSubmenuOpen(item.href) ? 'max-h-96 opacity-100 mt-1 ml-2 border-l border-sidebar-border pl-2' : 'max-h-0 opacity-0'
                    )}
                  >
                    {visibleChildren.map((child) => (
                      <NavLink
                        key={child.href}
                        to={child.href}
                        className={cn(
                          'flex items-center gap-2.5 px-3 py-2 text-sm rounded-lg transition-colors',
                          'text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-border',
                          isActive(child.href) && 'text-primary bg-primary/10 font-medium'
                        )}
                        role="menuitem"
                      >
                        <span className="flex h-4 w-4 items-center justify-center shrink-0">{child.icon}</span>
                        <span className="truncate">{child.label}</span>
                      </NavLink>
                    ))}
                  </div>
                </>
              ) : (
                <NavLink
                  to={item.href}
                  className={cn(
                    'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                    'text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-border',
                    isItemActive && 'text-primary bg-primary/10',
                    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
                  )}
                >
                  <span className="flex h-5 w-5 items-center justify-center shrink-0">{item.icon}</span>
                  <span className="truncate flex-1">{item.label}</span>
                  {item.badge && (
                    <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-primary text-primary-foreground text-xs font-medium px-1.5">
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              )}
            </div>
          )
        })}
      </nav>
      <div className="p-3 border-t border-sidebar-border">
        <Button
          variant="ghost"
          size="icon"
          className="w-full justify-start"
          onClick={() => setCollapsed(true)}
          aria-label="Colapsar menú"
        >
          <ChevronLeft className="h-5 w-5" />
          <span className="ml-2">Colapsar</span>
        </Button>
      </div>
    </aside>
  )
}