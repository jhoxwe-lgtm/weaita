import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/features/auth/store/authStore'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

class ApiClient {
  private client: AxiosInstance
  private refreshPromise: Promise<void> | null = null

  constructor() {
    this.client = axios.create({
      baseURL: API_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 30000,
      withCredentials: true,
    })

    this.setupInterceptors()

    this.get = this.client.get.bind(this.client)
    this.post = this.client.post.bind(this.client)
    this.put = this.client.put.bind(this.client)
    this.patch = this.client.patch.bind(this.client)
    this.delete = this.client.delete.bind(this.client)
  }

  private setupInterceptors() {
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true

          // Avoid refresh loop for auth endpoints
          if (originalRequest.url?.includes('/auth/refresh') || originalRequest.url?.includes('/auth/me')) {
            useAuthStore.getState().logout()
            if (window.location.pathname !== '/login') {
              window.location.href = '/login'
            }
            return Promise.reject(error)
          }

          try {
            await this.refreshAccessToken()
            return this.client(originalRequest)
          } catch {
            useAuthStore.getState().logout()
            if (window.location.pathname !== '/login') {
              window.location.href = '/login'
            }
            return Promise.reject(error)
          }
        }

        return Promise.reject(error)
      }
    )
  }

  private async refreshAccessToken(): Promise<void> {
    if (this.refreshPromise) {
      return this.refreshPromise
    }

    this.refreshPromise = (async () => {
      try {
        await axios.post(
          `${API_URL}/auth/refresh`,
          {},
          { withCredentials: true, headers: { 'Content-Type': 'application/json' } }
        )
      } finally {
        this.refreshPromise = null
      }
    })()

    return this.refreshPromise
  }

  get!: AxiosInstance['get']
  post!: AxiosInstance['post']
  put!: AxiosInstance['put']
  patch!: AxiosInstance['patch']
  delete!: AxiosInstance['delete']
}

export const apiClient = new ApiClient()

export const config = {
  apiUrl: API_URL,
  wsUrl: import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws',
}