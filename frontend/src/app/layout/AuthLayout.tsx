import { Outlet } from 'react-router-dom'
import { Package } from 'lucide-react'

export function AuthLayout() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-primary/5 via-background to-secondary/5 flex items-center justify-center p-4">
      <div className="absolute inset-0 overflow-hidden" aria-hidden="true">
        <div className="absolute -top-40 -right-40 h-96 w-96 rounded-full bg-primary/10 blur-3xl" />
        <div className="absolute -bottom-40 -left-40 h-96 w-96 rounded-full bg-secondary/10 blur-3xl" />
      </div>

      <div className="relative w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-primary text-primary-foreground mb-4">
            <Package className="h-8 w-8" />
          </div>
          <h1 className="text-3xl font-bold text-foreground">Weaita</h1>
          <p className="text-muted-foreground mt-1">Sistema de Gestión de Inventario y Ventas</p>
        </div>

        <div className="bg-card border border-border rounded-xl shadow-sm p-6 sm:p-8">
          <Outlet />
        </div>

        <p className="text-center text-sm text-muted-foreground mt-6">
          © 2024 Weaita. Todos los derechos reservados.
        </p>
      </div>
    </div>
  )
}