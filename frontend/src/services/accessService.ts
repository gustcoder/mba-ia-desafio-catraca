import type { Role, User } from '@/repositories/authRepository'

export type Access = 'allow' | 'login' | 'forbidden'

/** Decide se um usuário pode abrir uma rota que exige determinado papel. */
export function resolveAccess(required: Role | undefined, user: User | null): Access {
  if (!required) return 'allow'
  if (!user) return 'login'
  return user.role === required ? 'allow' : 'forbidden'
}
