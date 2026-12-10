import { expect, type Page } from '@playwright/test'

export const PASSWORD = 'catraca123'
export const ORG_A = 'org.a@catraca.test'
export const ORG_B = 'org.b@catraca.test'
export const PARTICIPANT = 'participante@catraca.test'

export async function login(page: Page, email: string, password = PASSWORD) {
  await page.goto('/entrar')
  await page.getByPlaceholder('E-mail').fill(email)
  await page.getByPlaceholder('Senha').fill(password)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByTestId('current-user')).toBeVisible()
}

export async function logout(page: Page) {
  await page.getByRole('button', { name: 'Sair' }).click()
  await expect(page.getByRole('link', { name: 'Entrar' })).toBeVisible()
}

/** datetime-local daqui a N dias às 21:00 (fuso de São Paulo). */
export function futureLocal(days = 30): string {
  const d = new Date(Date.now() + days * 86_400_000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T21:00`
}

export function pastLocal(): string {
  const d = new Date(Date.now() - 86_400_000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T21:00`
}

export function unique(prefix: string): string {
  return `${prefix} ${Date.now().toString(36)}${Math.floor(Math.random() * 1e4)}`
}

export async function createEvent(
  page: Page,
  data: { name: string; capacity: number; price: string; startsAt?: string; venue?: string },
): Promise<string> {
  await page.goto('/organizador/eventos/novo')
  await page.locator('input[name=name]').fill(data.name)
  await page.locator('input[name=startsAt]').fill(data.startsAt ?? futureLocal())
  await page.locator('input[name=venue]').fill(data.venue ?? 'Porão do Bar')
  await page.locator('input[name=capacity]').fill(String(data.capacity))
  await page.locator('input[name=price]').fill(data.price)
  await page.getByRole('button', { name: 'Criar' }).click()
  await expect(page).toHaveURL(/\/organizador\/eventos\/evt_/)
  return page.url().split('/').pop() as string
}

export async function publishEvent(page: Page, id: string) {
  await page.goto(`/organizador/eventos/${id}`)
  await page.getByTestId('publish').click()
  await expect(page.getByTestId('event-status')).toHaveText('publicado')
}

export async function signupParticipant(page: Page, name = 'Pessoa Compradora'): Promise<string> {
  const email = `${unique('c').replace(' ', '')}@example.com`
  await page.goto('/cadastro')
  await page.getByPlaceholder('Nome').fill(name)
  await page.getByPlaceholder('E-mail').fill(email)
  await page.getByPlaceholder('Senha').fill('segredo1')
  await page.getByRole('button', { name: 'Criar' }).click()
  await expect(page.getByTestId('current-user')).toHaveText(name)
  return email
}

export async function buyOnStorefront(page: Page, eventId: string, card = '4000000000000001') {
  await page.goto(`/eventos/${eventId}`)
  await page.locator('input[name=cardNumber]').fill(card)
  await page.getByRole('button', { name: 'Comprar' }).click()
}

export function storefrontCard(page: Page, eventId: string) {
  return page.locator(`[data-event-id="${eventId}"]`)
}
