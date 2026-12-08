import { describe, expect, it } from 'vitest'
import type { User } from '@/repositories/authRepository'
import { resolveAccess } from '@/services/accessService'

const participant: User = { id: 'usr_1', name: 'P', email: 'p@x.test', role: 'participant' }
const organizer: User = { id: 'usr_2', name: 'O', email: 'o@x.test', role: 'organizer' }

describe('resolveAccess', () => {
  it('libera rotas públicas para qualquer um', () => {
    expect(resolveAccess(undefined, null)).toBe('allow')
    expect(resolveAccess(undefined, participant)).toBe('allow')
  })

  it('manda visitante para o login na área de organizador', () => {
    expect(resolveAccess('organizer', null)).toBe('login')
  })

  it('bloqueia participante na área de organizador', () => {
    expect(resolveAccess('organizer', participant)).toBe('forbidden')
  })

  it('libera organizador na área de organizador', () => {
    expect(resolveAccess('organizer', organizer)).toBe('allow')
  })
})
