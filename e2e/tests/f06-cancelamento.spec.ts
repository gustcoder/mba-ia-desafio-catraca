import { expect, type Page, test } from '@playwright/test'
import {
  buyOnStorefront,
  createEvent,
  login,
  ORG_A,
  publishEvent,
  signupParticipant,
  storefrontCard,
  unique,
} from './support'

async function cancelOnManagePage(page: Page, id: string) {
  await page.goto(`/organizador/eventos/${id}`)
  await page.getByTestId('cancel').click()
  await page.getByTestId('confirm-cancel').click()
  await expect(page.getByTestId('event-status')).toHaveText('cancelado')
}


test('F06: cancelar pela página de gestão tira o evento da vitrine', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const id = await createEvent(org, { name: unique('Cancelavel'), capacity: 5, price: '50,00' })
  await publishEvent(org, id)

  const visitor = await browser.newPage()
  await visitor.goto('/')
  await expect(storefrontCard(visitor, id)).toHaveCount(1)

  await cancelOnManagePage(org, id)
  await visitor.reload()
  await expect(storefrontCard(visitor, id)).toHaveCount(0)
  await visitor.goto(`/eventos/${id}`)
  await expect(visitor.getByRole('heading', { name: 'Evento indisponível' })).toBeVisible()
})

test('F06: Meus ingressos mostra estornado e cancelado', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const name = unique('Estorno')
  const id = await createEvent(org, { name, capacity: 5, price: '50,00' })
  await publishEvent(org, id)

  const buyer = await browser.newPage()
  await signupParticipant(buyer)
  await buyOnStorefront(buyer, id, '4000000000000001') // aprovado em até 5 s
  await expect(buyer).toHaveURL(/\/meus-ingressos/)
  await expect
    .poll(
      async () => {
        await buyer.reload()
        return buyer.getByTestId('my-tickets').getByText('confirmado').count()
      },
      { timeout: 8_000, intervals: [500] },
    )
    .toBe(1)
  await buyOnStorefront(buyer, id, '4000000000000003') // lento: continua pendente
  await expect(buyer.getByTestId('my-tickets').getByText('pendente')).toHaveCount(1)

  await cancelOnManagePage(org, id)

  await buyer.reload()
  const statuses = buyer.getByTestId('my-tickets').locator('tr', { hasText: name }).getByTestId('ticket-status')
  await expect(statuses).toHaveCount(2)
  await expect(statuses).toContainText(['cancelado', 'estornado'], { ignoreCase: false })
})

test('F06: página de gestão bloqueia edição e republicação', async ({ page }) => {
  await login(page, ORG_A)
  const id = await createEvent(page, { name: unique('Bloqueado'), capacity: 5, price: '10,00' })
  await publishEvent(page, id)
  await cancelOnManagePage(page, id)
  await page.reload()
  await expect(page.getByTestId('edit-locked')).toHaveText('Evento cancelado: não pode ser editado nem republicado.')
  await expect(page.locator('input[name=name]')).toBeDisabled()
  await expect(page.getByRole('button', { name: 'Salvar' })).toHaveCount(0)
  await expect(page.getByTestId('publish')).toHaveCount(0)
  await expect(page.getByTestId('cancel')).toHaveCount(0)
})
