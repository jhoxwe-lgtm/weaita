import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import type { User, Permission } from '../api/types'
import { authApi } from '../api/authApi'

interface AuthState {
  user: User | null
  permissions: Permission[]
  isLoading: boolean
  isInitialized: boolean

  setUser: (user: User | null) => void
  setPermissions: (permissions: Permission[]) => void
  setLoading: (loading: boolean) => void
  setInitialized: (initialized: boolean) => void

  login: (user: User, permissions: Permission[]) => void
  logout: () => void
  initializeAuth: () => Promise<void>
  hasPermission: (permission: string) => boolean
  hasRole: (role: string) => boolean
  updateUser: (updates: Partial<User>) => void
}

const STORAGE_KEY = 'weaita-auth'

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      permissions: [],
      isLoading: true,
      isInitialized: false,

      setUser: (user) => set({ user }),
      setPermissions: (permissions) => set({ permissions }),
      setLoading: (isLoading) => set({ isLoading }),
      setInitialized: (isInitialized) => set({ isInitialized }),

      login: (user, permissions) =>
        set({ user, permissions, isLoading: false }),

      logout: () =>
        set({
          user: null,
          permissions: [],
          isLoading: false,
        }),

      initializeAuth: async () => {
        try {
          const user = await authApi.me()
          const permissions = await authApi.getPermissions()
          set({ user, permissions, isLoading: false, isInitialized: true })
        } catch {
          set({ user: null, permissions: [], isLoading: false, isInitialized: true })
        }
      },

      hasPermission: (permission: string) => {
        const { permissions } = get()
        return permissions.some((p) => p.name === permission || p.name === '*:*')
      },

      hasRole: (role: string) => {
        const { user } = get()
        return user?.roles?.some((r) => r.name === role) ?? false
      },

      updateUser: (updates) =>
        set((state) => ({
          user: state.user ? { ...state.user, ...updates } : null,
        })),
    }),
    {
      name: STORAGE_KEY,
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        permissions: state.permissions,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          state.setInitialized(false)
        }
      },
    }
  )
)