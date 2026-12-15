import { cn } from '@/shared/utils/helpers'

export function ModulePlaceholder({ title = 'Módulo en construcción' }: { title?: string }) {
  return (
    <div className={cn('flex flex-col items-center justify-center min-h-[40vh] text-center gap-4')}>
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="text-muted-foreground">Esta sección estará disponible en la próxima fase.</p>
    </div>
  )
}