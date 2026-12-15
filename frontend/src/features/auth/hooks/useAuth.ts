import { useAuthStore } from '../store/authStore'
import { authApi } from '../api/authApi'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useLocation } from 'react-router-dom'
import { toast } from 'sonner'

export function useAuth() {
  const {
    user,
    permissions,
    isLoading,
    isInitialized,
    hasPermission,
    hasRole,
    logout: storeLogout,
    setUser,
    setPermissions,
  } = useAuthStore()

  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const location = useLocation()

  const loginMutation = useMutation({
    mutationFn: authApi.login,
    onSuccess: (data) => {
      setUser(data.user)
      setPermissions(data.permissions)
      queryClient.invalidateQueries({ queryKey: ['auth'] })

      const from = (location.state as { from?: string })?.from || '/dashboard'
      navigate(from, { replace: true })

      toast.success(`Bienvenido, ${data.user.full_name}`)
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || error.response?.data?.error?.message || 'Credenciales inválidas'
      toast.error(message)
    },
  })

  const registerMutation = useMutation({
    mutationFn: authApi.register,
    onSuccess: (data) => {
      setUser(data.user)
      setPermissions(data.permissions)
      queryClient.invalidateQueries({ queryKey: ['auth'] })
      navigate('/dashboard', { replace: true })
      toast.success('Cuenta creada exitosamente')
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || error.response?.data?.error?.message || 'Error al registrar'
      toast.error(message)
    },
  })

  const logoutMutation = useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      storeLogout()
      queryClient.clear()
      navigate('/login', { replace: true })
      toast.success('Sesión cerrada')
    },
    onError: () => {
      storeLogout()
      queryClient.clear()
      navigate('/login', { replace: true })
    },
  })

  const forgotPasswordMutation = useMutation({
    mutationFn: authApi.forgotPassword,
    onSuccess: () => {
      toast.success('Si el email existe, recibirás instrucciones para restablecer tu contraseña')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || error.response?.data?.error?.message || 'Error al solicitar restablecimiento')
    },
  })

  const resetPasswordMutation = useMutation({
    mutationFn: authApi.resetPassword,
    onSuccess: () => {
      toast.success('Contraseña restablecida correctamente')
      navigate('/login', { replace: true })
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || error.response?.data?.error?.message || 'Error al restablecer contraseña')
    },
  })

  const changePasswordMutation = useMutation({
    mutationFn: authApi.changePassword,
    onSuccess: () => {
      toast.success('Contraseña cambiada correctamente')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || error.response?.data?.error?.message || 'Error al cambiar contraseña')
    },
  })

  const updateProfileMutation = useMutation({
    mutationFn: authApi.updateProfile,
    onSuccess: (data) => {
      setUser(data)
      toast.success('Perfil actualizado')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || error.response?.data?.error?.message || 'Error al actualizar perfil')
    },
  })

  return {
    user,
    permissions,
    isLoading,
    isAuthenticated: !!user,
    isInitialized,
    hasPermission,
    hasRole,

    login: loginMutation.mutateAsync,
    register: registerMutation.mutateAsync,
    logout: logoutMutation.mutateAsync,
    forgotPassword: forgotPasswordMutation.mutateAsync,
    resetPassword: resetPasswordMutation.mutateAsync,
    changePassword: changePasswordMutation.mutateAsync,
    updateProfile: updateProfileMutation.mutateAsync,

    isLoggingIn: loginMutation.isPending,
    isRegistering: registerMutation.isPending,
    isLoggingOut: logoutMutation.isPending,
    isResettingPassword: resetPasswordMutation.isPending,
    isChangingPassword: changePasswordMutation.isPending,
    isUpdatingProfile: updateProfileMutation.isPending,
  }
}