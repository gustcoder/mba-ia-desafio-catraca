import { http } from '@/http/client'

export type Role = 'participant' | 'organizer'

export interface User {
  id: string
  name: string
  email: string
  role: Role
}

export const authRepository = {
  me: () => http.get<User>('/api/auth/me'),
  login: (email: string, password: string) => http.post<User>('/api/auth/login', { email, password }),
  signup: (name: string, email: string, password: string) =>
    http.post<User>('/api/auth/signup', { name, email, password }),
  logout: () => http.post<void>('/api/auth/logout'),
}
