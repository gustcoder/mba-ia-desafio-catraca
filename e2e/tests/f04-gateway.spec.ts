import { expect, type Page, test } from '@playwright/test'
import {
  buyOnStorefront,
  createEvent,
  login,
  logout,
  ORG_A,
  publishEvent,
  signupParticipant,
  storefrontCard,
  unique,
} from './support'

const CONFIRM_LIMIT_MS = 5_000

/** Compra pela vitrine e devolve o instante em que a resposta (202, pendente) chegou ao navegador. */
async function buyAndMark(page: Page, eventId: string, card: string): Promise<number> {
  const response = page.waitForResponse(
    (r) => r.url().endsWith(`/api/events/${eventId}/purchases`) && r.request().method() === 'POST',
  )
  await buyOnStorefront(page, eventId, card)
  const r = await response
  const answeredAt = Date.now()
  expect(r.status()).toBe(202)
  expect((await r.json()).status).toBe('pending')
  return answeredAt
}

/**
 * Recarrega Meus ingressos até o ingresso do evento mostrar `expected`, no máximo até `limitMs`
 * depois da resposta da compra. Devolve quanto tempo levou (medido no início do recarregamento).
 */
async function reloadUntilStatus(
  page: Page,
  eventName: string,
  expected: string,
  answeredAt: number,
  limitMs = CONFIRM_LIMIT_MS,
): Promise<number> {
  const status = page
    .getByTestId('my-tickets')
    .locator('tr', { hasText: eventName })
    .getByTestId('ticket-status')
  let last = ''
  while (Date.now() - answeredAt <= limitMs) {
    const startedAt = Date.now()
    await page.goto('/meus-ingressos')
    await expect(status).toBeVisible()
    last = (await status.textContent())?.trim() ?? ''
    if (last === expected) return startedAt - answeredAt
    await page.waitForTimeout(250)
  }
  throw new Error(`após ${limitMs} ms o ingresso de "${eventName}" estava "${last}", esperado "${expected}"`)
}

async function publishedEvent(page: Page, capacity: number): Promise<{ id: string; name: string }> {
  await login(page, ORG_A)
  const name = unique('Gateway')
  const id = await createEvent(page, { name, capacity, price: '30,00' })
  await publishEvent(page, id)
  await logout(page)
  return { id, name }
}

test('F04: 0001 confirma em até 5 s em Meus ingressos', async ({ page }) => {
  const { id, name } = await publishedEvent(page, 5)
  await signupParticipant(page)

  const answeredAt = await buyAndMark(page, id, '4000000000000001')
  await expect(page).toHaveURL(/\/meus-ingressos/)
  const row = page.getByTestId('my-tickets').locator('tr', { hasText: name })
  await expect(row.getByTestId('ticket-status')).toHaveText('pendente')

  const elapsed = await reloadUntilStatus(page, name, 'confirmado', answeredAt)
  expect(elapsed).toBeLessThanOrEqual(CONFIRM_LIMIT_MS)
})

test('F04: 0002 recusa e devolve a vaga na vitrine', async ({ page }) => {
  const { id, name } = await publishedEvent(page, 1)
  await page.goto('/')
  await expect(storefrontCard(page, id)).toContainText('1 vagas disponíveis')
  await signupParticipant(page)

  const answeredAt = await buyAndMark(page, id, '4000000000000002')
  await expect(page).toHaveURL(/\/meus-ingressos/)
  const row = page.getByTestId('my-tickets').locator('tr', { hasText: name })
  await expect(row.getByTestId('ticket-status')).toHaveText('pendente')

  // Enquanto pendente, o ingresso ocupa a única vaga.
  await page.goto('/')
  await expect(storefrontCard(page, id).getByTestId('sold-out')).toHaveText('Ingressos esgotados')

  await reloadUntilStatus(page, name, 'recusado', answeredAt)

  // Recusado não ocupa vaga: ela volta na vitrine, com o botão Comprar.
  await page.goto('/')
  await expect(storefrontCard(page, id)).toContainText('1 vagas disponíveis')
  await expect(storefrontCard(page, id).getByTestId('sold-out')).toHaveCount(0)
  await expect(storefrontCard(page, id).getByRole('button', { name: 'Comprar' })).toBeVisible()
})
