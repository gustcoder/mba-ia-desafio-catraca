import { type APIRequestContext, expect, type Page, test } from '@playwright/test'
import { createEvent, login, logout, ORG_A, ORG_B, PARTICIPANT, publishEvent, unique } from './support'

const KEY = { 'X-Api-Key': 'catraca-partner-dev-key' }

async function partnerBuy(request: APIRequestContext, eventId: string, card: string) {
  const r = await request.post(`/api/partner/events/${eventId}/purchases`, {
    headers: KEY,
    data: { buyerEmail: `${unique('op').replace(' ', '')}@example.com`, cardNumber: card },
  })
  expect(r.status()).toBe(202)
  return (await r.json()) as { ticketId: string; code: string }
}

async function waitStatus(request: APIRequestContext, ticketId: string, status: string) {
  await expect
    .poll(async () => (await (await request.get(`/api/partner/tickets/${ticketId}`, { headers: KEY })).json()).status, {
      timeout: 8_000,
      intervals: [300],
    })
    .toBe(status)
}

async function checkIn(page: Page, code: string) {
  await page.locator('input[name=code]').fill(code)
  await page.getByRole('button', { name: 'Validar' }).click()
  return page.getByTestId('checkin-message')
}

function stat(page: Page, key: string) {
  return page.getByTestId(`stat-${key}`).locator('dd')
}

test('F07: check-in exibe a mensagem exata de cada situação', async ({ page }) => {
  await login(page, ORG_A)
  const id = await createEvent(page, { name: unique('Porta'), capacity: 5, price: '30,00' })
  await publishEvent(page, id)
  const ok = await partnerBuy(page.request, id, '4000000000000001')
  const slow = await partnerBuy(page.request, id, '4000000000000003')
  await waitStatus(page.request, ok.ticketId, 'confirmed')

  await page.goto(`/organizador/eventos/${id}`)
  await expect(await checkIn(page, ok.code)).toHaveText('Entrada liberada')
  await expect(await checkIn(page, ok.code)).toHaveText('Ingresso já utilizado')
  await expect(await checkIn(page, slow.code)).toHaveText('Ingresso não confirmado')
  await expect(await checkIn(page, 'ZZZZZZZZ')).toHaveText('Ingresso inválido para este evento')

  // Evento cancelado: o código antes confirmado passa a resultar em "Evento cancelado"
  const id2 = await createEvent(page, { name: unique('Cancelado'), capacity: 5, price: '30,00' })
  await publishEvent(page, id2)
  const t6 = await partnerBuy(page.request, id2, '4000000000000001')
  await waitStatus(page.request, t6.ticketId, 'confirmed')
  await page.goto(`/organizador/eventos/${id2}`)
  await page.getByTestId('cancel').click()
  await page.getByTestId('confirm-cancel').click()
  await expect(page.getByTestId('event-status')).toHaveText('cancelado')
  await expect(await checkIn(page, t6.code)).toHaveText('Evento cancelado')
  // Código de outro evento continua inválido
  await expect(await checkIn(page, ok.code)).toHaveText('Ingresso inválido para este evento')
  await expect(stat(page, 'refunded')).toHaveText('1')
  await expect(stat(page, 'revenueCents')).toHaveText(/R\$\s0,00/)
})

test('F07: painel bate com os ingressos', async ({ page }) => {
  await login(page, ORG_A)
  const id = await createEvent(page, { name: unique('Painel'), capacity: 2, price: '100,00' })
  await publishEvent(page, id)
  const c1 = await partnerBuy(page.request, id, '4000000000000001')
  const t3 = await partnerBuy(page.request, id, '4000000000000001')
  await waitStatus(page.request, c1.ticketId, 'confirmed')
  await waitStatus(page.request, t3.ticketId, 'confirmed')

  await page.goto(`/organizador/eventos/${id}`)
  await page.locator('input[name=price]').fill('150,00')
  await page.locator('input[name=capacity]').fill('3')
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page.getByText('Alterações salvas.')).toBeVisible()
  const t4 = await partnerBuy(page.request, id, '4000000000000001')
  await waitStatus(page.request, t4.ticketId, 'confirmed')

  await page.reload()
  await expect(stat(page, 'confirmed')).toHaveText('3')
  await expect(stat(page, 'pending')).toHaveText('0')
  await expect(stat(page, 'checkIns')).toHaveText('0')
  await expect(stat(page, 'availableSeats')).toHaveText('0')
  await expect(stat(page, 'revenueCents')).toHaveText(/R\$\s350,00/)
  await expect(stat(page, 'refunded')).toHaveText('0')

  await expect(await checkIn(page, c1.code)).toHaveText('Entrada liberada')
  await expect(stat(page, 'checkIns')).toHaveText('1')
  await expect(stat(page, 'confirmed')).toHaveText('3')
})

test('F07: outro organizador, participante e visitante não veem o painel', async ({ page }) => {
  await login(page, ORG_A)
  const name = unique('Sigilo')
  const id = await createEvent(page, { name, capacity: 2, price: '10,00' })
  await publishEvent(page, id)
  const url = `/organizador/eventos/${id}`
  await page.goto(url)
  await expect(page.getByTestId('dashboard')).toBeVisible()
  await logout(page)

  for (const email of [ORG_B, PARTICIPANT]) {
    await login(page, email)
    await page.goto(url)
    await expect(page.getByTestId('dashboard')).toHaveCount(0)
    await expect(page.getByTestId('checkin')).toHaveCount(0)
    await expect(page.getByText(name)).toHaveCount(0)
    await logout(page)
  }
  await page.goto(url)
  await expect(page).toHaveURL(/\/entrar/)
  await expect(page.getByTestId('dashboard')).toHaveCount(0)
})
