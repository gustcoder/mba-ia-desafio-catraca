import { expect, type Page, test } from '@playwright/test'
import { buyOnStorefront, createEvent, login, ORG_A, publishEvent, signupParticipant, unique } from './support'

async function newEvent(org: Page, name: string, price = '50,00') {
  const id = await createEvent(org, { name, capacity: 5, price })
  await publishEvent(org, id)
  return id
}

function row(page: Page, eventName: string) {
  return page.getByTestId('my-tickets').locator('tr[data-ticket-id]', { hasText: eventName })
}

async function waitStatus(page: Page, eventName: string, label: string, timeout = 8_000) {
  await expect(page).toHaveURL(/\/meus-ingressos/)
  await expect
    .poll(
      async () => {
        await page.reload()
        return row(page, eventName).getByTestId('ticket-status').textContent()
      },
      { timeout, intervals: [500] },
    )
    .toBe(label)
}

async function openHistory(page: Page, eventName: string) {
  await row(page, eventName).getByTestId('ticket-details').click()
  return page.getByTestId('ticket-history').getByTestId('history-entry')
}

test('F08: detalhes explicam a recusa', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const name = unique('Recusa')
  const id = await newEvent(org, name)

  const buyer = await browser.newPage()
  await signupParticipant(buyer)
  await buyOnStorefront(buyer, id, '4111111111114567')
  await waitStatus(buyer, name, 'recusado')
  const entries = await openHistory(buyer, name)
  await expect(entries).toHaveCount(2)
  await expect(entries.nth(0)).toContainText('Compra registrada com o cartão final 4567')
  await expect(entries.nth(1)).toContainText(
    'Pagamento recusado pela operadora do cartão. Nenhum valor foi cobrado; para tentar de novo, faça uma nova compra com outro cartão.',
  )
  await row(buyer, name).getByTestId('ticket-details').click()
  await expect(buyer.getByTestId('ticket-history')).toHaveCount(0)
})

test('F08: detalhes de pagamento aprovado e check-in', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const name = unique('Aprovado')
  const id = await newEvent(org, name)

  const buyer = await browser.newPage()
  await signupParticipant(buyer)
  await buyOnStorefront(buyer, id, '4000000000000001')
  await expect(buyer).toHaveURL(/\/meus-ingressos/)
  let entries = await openHistory(buyer, name)
  await expect(entries.last()).toContainText('Aguardando a resposta da operadora do cartão')
  await waitStatus(buyer, name, 'confirmado')
  const code = (await row(buyer, name).getByTestId('ticket-code').textContent())!.trim()

  await org.goto(`/organizador/eventos/${id}`)
  await org.locator('input[name=code]').fill(code)
  await org.getByRole('button', { name: 'Validar' }).click()
  await expect(org.getByTestId('checkin-message')).toHaveText('Entrada liberada')

  await buyer.reload()
  entries = await openHistory(buyer, name)
  await expect(entries).toHaveText([
    /Compra registrada com o cartão final 0001/,
    /Pagamento aprovado/,
    /Entrada registrada no evento/,
  ])
})

test('F08: detalhes de evento cancelado', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const name = unique('Cancelado')
  const id = await newEvent(org, name)

  const buyer = await browser.newPage()
  await signupParticipant(buyer)
  await buyOnStorefront(buyer, id, '4000000000000001')
  await waitStatus(buyer, name, 'confirmado')
  await buyOnStorefront(buyer, id, '4000000000000003') // lento: fica pendente
  await expect(buyer).toHaveURL(/\/meus-ingressos/)
  await expect(row(buyer, name)).toHaveCount(2)

  await org.goto(`/organizador/eventos/${id}`)
  await org.getByTestId('cancel').click()
  await org.getByTestId('confirm-cancel').click()
  await expect(org.getByTestId('event-status')).toHaveText('cancelado')

  await buyer.reload()
  const rows = row(buyer, name)
  await expect(rows).toHaveCount(2)
  for (const i of [0, 1]) await rows.nth(i).getByTestId('ticket-details').click()
  const history = buyer.getByTestId('ticket-history')
  await expect(history).toHaveCount(2)
  await expect(buyer.getByTestId('my-tickets')).toContainText('Evento cancelado pelo organizador. O valor pago foi estornado.')
  await expect(buyer.getByTestId('my-tickets')).toContainText(
    'Evento cancelado pelo organizador antes da confirmação do pagamento. Nenhum valor foi cobrado.',
  )
})
