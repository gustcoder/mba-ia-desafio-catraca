import { expect, test, type APIRequestContext } from '@playwright/test'
import { createEvent, login, logout, ORG_A, publishEvent, storefrontCard, unique } from './support'

const PARTNER_KEY = 'catraca-partner-dev-key'

function partnerBuy(request: APIRequestContext, eventId: string, buyerEmail: string) {
  return request.post(`/api/partner/events/${eventId}/purchases`, {
    headers: { 'X-Api-Key': PARTNER_KEY },
    data: { buyerEmail, cardNumber: '4000000000000001' },
  })
}

test('F05: esgotado por compras da API aparece como Ingressos esgotados na vitrine', async ({ page }) => {
  await login(page, ORG_A)
  const name = unique('Parceiro')
  const id = await createEvent(page, { name, capacity: 2, price: '30,00' })
  await publishEvent(page, id)
  await logout(page)

  await page.goto('/')
  await expect(storefrontCard(page, id)).toContainText('2 vagas disponíveis')

  // Duas compras pela API de parceiros ocupam toda a lotação
  for (const n of [1, 2]) {
    const r = await partnerBuy(page.request, id, `parceiro${n}@example.com`)
    expect(r.status()).toBe(202)
    expect(await r.json()).toMatchObject({ status: 'pending' })
  }
  const extra = await partnerBuy(page.request, id, 'parceiro3@example.com')
  expect(extra.status()).toBe(409)
  expect(await extra.json()).toEqual({ error: 'sold_out' })

  // A vitrine (mesma lotação) mostra o esgotado no lugar do botão Comprar
  await page.goto('/')
  await expect(storefrontCard(page, id).getByTestId('sold-out')).toHaveText('Ingressos esgotados')
  await expect(storefrontCard(page, id).getByRole('button', { name: 'Comprar' })).toHaveCount(0)
})
