import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(value: number | string, currency = 'ARS') {
  const num = typeof value === 'string' ? Number(value) : value
  return new Intl.NumberFormat('es-AR', { style: 'currency', currency }).format(num)
}

export function formatDate(value: string | Date) {
  const date = typeof value === 'string' ? new Date(value) : value
  return new Intl.DateTimeFormat('es-AR').format(date)
}