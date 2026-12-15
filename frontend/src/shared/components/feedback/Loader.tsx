import { cn } from '@/shared/utils/helpers'

export interface LoadingScreenProps {
  size?: 'sm' | 'md' | 'lg' | 'xl'
  text?: string
  className?: string
  fullScreen?: boolean
}

export function LoadingScreen({
  size = 'md',
  text,
  className,
  fullScreen = false,
}: LoadingScreenProps) {
  const sizeClasses = {
    sm: 'h-4 w-4 border-2',
    md: 'h-8 w-8 border-3',
    lg: 'h-12 w-12 border-4',
    xl: 'h-16 w-16 border-4',
  }

  const textSizes = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-base',
    xl: 'text-lg',
  }

  const content = (
    <div
      className={cn(
        'flex flex-col items-center justify-center gap-3',
        fullScreen && 'fixed inset-0 z-50 bg-background/80 backdrop-blur-sm'
      )}
    >
      <div
        className={cn(
          'rounded-full border-primary/20 border-t-primary animate-spin',
          sizeClasses[size]
        )}
        role="status"
        aria-label="Cargando"
      />
      {text && <p className={cn('text-muted-foreground', textSizes[size])}>{text}</p>}
    </div>
  )

  if (fullScreen) {
    return <div className={className}>{content}</div>
  }

  return <div className={cn('flex items-center justify-center min-h-[100px]', className)}>{content}</div>
}

export function LoadingSpinner({
  size = 'md',
  className,
}: {
  size?: 'sm' | 'md' | 'lg' | 'xl'
  className?: string
}) {
  const sizeClasses = {
    sm: 'h-4 w-4 border-2',
    md: 'h-6 w-6 border-2',
    lg: 'h-8 w-8 border-3',
    xl: 'h-10 w-10 border-3',
  }

  return (
    <div
      className={cn(
        'rounded-full border-primary/20 border-t-primary animate-spin',
        sizeClasses[size],
        className
      )}
      role="status"
      aria-label="Cargando"
    />
  )
}

export function LoadingDots({
  size = 'md',
  className,
  color = 'primary',
}: {
  size?: 'sm' | 'md' | 'lg'
  className?: string
  color?: 'primary' | 'secondary' | 'muted'
}) {
  const sizeClasses = {
    sm: 'h-1.5 w-1.5',
    md: 'h-2.5 w-2.5',
    lg: 'h-3.5 w-3.5',
  }

  const colors = {
    primary: 'bg-primary',
    secondary: 'bg-secondary',
    muted: 'bg-muted-foreground',
  }

  return (
    <div className={cn('flex gap-1 items-center', className)} role="status" aria-label="Cargando">
      {[1, 2, 3].map((i) => (
        <div
          key={i}
          className={cn(
            'rounded-full animate-bounce',
            sizeClasses[size],
            colors[color],
            i === 2 && 'delay-100',
            i === 3 && 'delay-200'
          )}
        />
      ))}
    </div>
  )
}

export function LoadingSkeleton({
  className,
  variant = 'text',
  width,
  height,
  count = 1,
}: {
  className?: string
  variant?: 'text' | 'card' | 'table' | 'circle' | 'rectangular'
  width?: string | number
  height?: string | number
  count?: number
}) {
  const baseClasses = 'animate-pulse bg-muted rounded'

  const variants = {
    text: 'h-4 w-full',
    card: 'h-32 w-full rounded-lg',
    table: 'h-12 w-full',
    circle: 'rounded-full',
    rectangular: 'rounded-md',
  }

  const items = Array.from({ length: count }, (_, i) => (
    <div
      key={i}
      className={cn(
        baseClasses,
        variants[variant],
        width && `w-[${width}]`,
        height && `h-[${height}]`,
        className
      )}
    />
  ))

  return <div className={cn('space-y-3', className)}>{items}</div>
}