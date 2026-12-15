import { useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { Input } from '@/shared/components/ui/Input'
import { Button } from '@/shared/components/ui/Button'

export function ForgotPasswordPage() {
  const { forgotPassword } = useAuth()
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    await forgotPassword({ email })
    setMessage('Si el email existe, recibirás instrucciones.')
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <form onSubmit={handleSubmit} className="w-full max-w-md space-y-4 bg-card p-6 rounded-lg shadow">
        <h1 className="text-2xl font-bold text-center">Recuperar contraseña</h1>
        <Input label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        {message && <p className="text-sm text-muted-foreground">{message}</p>}
        <Button type="submit" className="w-full">
          Enviar
        </Button>
      </form>
    </div>
  )
}