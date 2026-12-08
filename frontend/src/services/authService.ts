import { ApiError } from '@/http/client'
import { authRepository, type User } from '@/repositories/authRepository'

const MESSAGES: Record<string, string> = {
  invalid_credentials: 'E-mail ou senha incorretos.',
  email_taken: 'Já existe uma conta com este e-mail.',
  invalid_request: 'Confira os campos: nome, e-mail válido e senha com pelo menos 6 caracteres.',
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return MESSAGES[error.code] ?? 'Não foi possível concluir. Tente novamente.'
  return 'Falha de comunicação com o servidor.'
}

export const authService = {
  async currentUser(): Promise<User | null> {
    try {
      return await authRepository.me()
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null
      throw error
    }
  },
  login: (email: string, password: string) => authRepository.login(email.trim(), password),
  signup: (name: string, email: string, password: string) =>
    authRepository.signup(name.trim(), email.trim(), password),
  logout: () => authRepository.logout(),
}
