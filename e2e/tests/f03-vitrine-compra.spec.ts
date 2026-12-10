import { expect, test } from '@playwright/test'
import {
  buyOnStorefront,
  createEvent,
  login,
  logout,
  ORG_A,
  PARTICIPANT,
  publishEvent,
  signupParticipant,
  storefrontCard,
  unique,
} from './support'

test('F03: rascunho fora da vitrine; publicado aparece com vagas', async ({ page }) => {
  await login(page, ORG_A)
  const name = unique('Vitrine')
  const id = await createEvent(page, { name, capacity: 2, price: '100,00' })
  await logout(page)
  await page.goto('/')
  await expect(storefrontCard(page, id)).toHaveCount(0)

  await login(page, ORG_A)
  await publishEvent(page, id)
  await logout(page)
  await page.goto('/')
  await expect(storefrontCard(page, id)).toContainText(name)
  await expect(storefrontCard(page, id)).toContainText('2 vagas disponíveis')
  await expect(storefrontCard(page, id)).toContainText('R$ 100,00')
})

test('F03: conta nova compra na vitrine e vê o ingresso pendente em Meus ingressos', async ({ page }) => {
  await login(page, ORG_A)
  const name = unique('Compra')
  const id = await createEvent(page, { name, capacity: 5, price: '50,00' })
  await publishEvent(page, id)
  await logout(page)

  await signupParticipant(page)
  await buyOnStorefront(page, id)
  await expect(page).toHaveURL(/\/meus-ingressos/)
  const row = page.getByTestId('my-tickets').locator('tr', { hasText: name })
  await expect(row.getByTestId('ticket-status')).toHaveText('pendente')
  await expect(row.getByTestId('ticket-code')).toHaveText(/^[A-HJ-NP-Z2-9]{8}$/)
  await logout(page)

  await login(page, PARTICIPANT)
  await page.goto('/meus-ingressos')
  await expect(page.getByText(name)).toHaveCount(0)
})

test('F03: esgotado mostra "Ingressos esgotados" na vitrine e na tentativa de compra', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const id = await createEvent(org, { name: unique('Lotado'), capacity: 1, price: '20,00' })
  await publishEvent(org, id)

  // Comprador 2 abre o detalhe enquanto ainda há vaga
  const late = await browser.newPage()
  await signupParticipant(late, 'Atrasado')
  await late.goto(`/eventos/${id}`)
  await expect(late.locator('input[name=cardNumber]')).toBeVisible()

  // Comprador 1 leva a última vaga
  const first = await browser.newPage()
  await signupParticipant(first, 'Primeiro')
  await buyOnStorefront(first, id)
  await expect(first).toHaveURL(/\/meus-ingressos/)

  // Vitrine: "Ingressos esgotados" no lugar do botão Comprar
  await first.goto('/')
  await expect(storefrontCard(first, id).getByTestId('sold-out')).toHaveText('Ingressos esgotados')
  await expect(storefrontCard(first, id).getByRole('button', { name: 'Comprar' })).toHaveCount(0)

  // Tentativa com a página já aberta: resposta "Ingressos esgotados"
  await late.locator('input[name=cardNumber]').fill('4000000000000001')
  await late.getByRole('button', { name: 'Comprar' }).click()
  await expect(late.getByTestId('purchase-error')).toHaveText('Ingressos esgotados')
})

test('F03: visitante é levado ao login e organizador não compra', async ({ page }) => {
  await login(page, ORG_A)
  const id = await createEvent(page, { name: unique('Guard'), capacity: 3, price: '10,00' })
  await publishEvent(page, id)
  await page.goto(`/eventos/${id}`)
  await expect(page.getByText('Organizadores não compram pela vitrine.')).toBeVisible()
  await logout(page)
  await page.goto(`/eventos/${id}`)
  await page.getByRole('button', { name: 'Entrar para comprar' }).click()
  await expect(page).toHaveURL(/\/entrar\?next=/)
})

test('F03: lotação abaixo das vagas ocupadas pela vitrine é rejeitada na página de gestão', async ({
  browser,
}) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const id = await createEvent(org, { name: unique('Lotacao'), capacity: 3, price: '10,00' })
  await publishEvent(org, id)
  const buyer = await browser.newPage()
  await signupParticipant(buyer)
  await buyOnStorefront(buyer, id)
  await expect(buyer).toHaveURL(/\/meus-ingressos/)
  await buyOnStorefront(buyer, id)
  await expect(buyer).toHaveURL(/\/meus-ingressos/)

  await org.goto(`/organizador/eventos/${id}`)
  await org.locator('input[name=capacity]').fill('1')
  await org.getByRole('button', { name: 'Salvar' }).click()
  await expect(org.getByRole('alert')).toHaveText('A lotação não pode ficar menor que as vagas já ocupadas.')
  await org.locator('input[name=capacity]').fill('4')
  await org.getByRole('button', { name: 'Salvar' }).click()
  await expect(org.getByText('Alterações salvas.')).toBeVisible()
})

test('F03: campo do cartão aceita no máximo 16 dígitos, agrupados de 4 em 4', async ({ browser }) => {
  const org = await browser.newPage()
  await login(org, ORG_A)
  const id = await createEvent(org, { name: unique('Mascara'), capacity: 5, price: '10,00' })
  await publishEvent(org, id)

  const page = await browser.newPage()
  await signupParticipant(page)
  await page.goto(`/eventos/${id}`)
  const input = page.locator('input[name=cardNumber]')
  await input.pressSequentially('4000a000000000001999')
  await expect(input).toHaveValue('4000 0000 0000 0001')
  await page.getByRole('button', { name: 'Comprar' }).click()
  await expect(page).toHaveURL(/\/meus-ingressos/)
})
