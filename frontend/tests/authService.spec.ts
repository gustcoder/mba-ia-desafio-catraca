import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/http/client'
import { authService, errorMessage } from '@/services/authService'

afterEach(() => vi.unstubAllGlobals())

describe('authService', () => {
  it('traduz códigos de erro da API para mensagens', () => {
    expect(errorMessage(new ApiError(401, 'invalid_credentials'))).toBe('E-mail ou senha incorretos.')
    expect(errorMessage(new ApiError(409, 'email_taken'))).toBe('Já existe uma conta com este e-mail.')
    expect(errorMessage(new Error('x'))).toBe('Falha de comunicação com o servidor.')
  })

  it('currentUser devolve null quando não há sessão (401)', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify({ error: 'unauthorized' }), { status: 401 })),
    )
    await expect(authService.currentUser()).resolves.toBeNull()
  })
})
