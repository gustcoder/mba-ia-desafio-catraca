import { expect, test } from '@playwright/test'
import { createEvent, login, logout, ORG_A, ORG_B, PARTICIPANT, pastLocal, unique } from './support'

test('F02: criar rascunho, publicar e editar pela página de gestão', async ({ page }) => {
  await login(page, ORG_A)
  const name = unique('Jazz')
  const id = await createEvent(page, { name, capacity: 2, price: '100,00' })
  await expect(page.getByTestId('event-status')).toHaveText('rascunho')

  await page.goto('/')
  await expect(page.getByText(name)).toHaveCount(0)

  await page.goto(`/organizador/eventos/${id}`)
  await page.getByTestId('publish').click()
  await expect(page.getByTestId('event-status')).toHaveText('publicado')

  await page.locator('input[name=price]').fill('150,00')
  await page.locator('input[name=capacity]').fill('3')
  await page.getByRole('button', { name: 'Salvar' }).click()
  await expect(page.getByText('Alterações salvas.')).toBeVisible()
  await page.reload()
  await expect(page.locator('input[name=price]')).toHaveValue('150,00')
  await expect(page.locator('input[name=capacity]')).toHaveValue('3')
})

test('F02: data no passado é rejeitada', async ({ page }) => {
  await login(page, ORG_A)
  await page.goto('/organizador/eventos/novo')
  await page.locator('input[name=name]').fill(unique('Passado'))
  await page.locator('input[name=startsAt]').fill(pastLocal())
  await page.locator('input[name=venue]').fill('Bar')
  await page.locator('input[name=capacity]').fill('2')
  await page.locator('input[name=price]').fill('10,00')
  await page.getByRole('button', { name: 'Criar' }).click()
  await expect(page.getByRole('alert')).toHaveText('A data de início precisa estar no futuro.')
  await expect(page).toHaveURL(/\/organizador\/eventos\/novo/)
})

test('F02: outro organizador, participante e visitante não veem dados do evento pela URL direta', async ({
  page,
}) => {
  await login(page, ORG_A)
  const name = unique('Privado')
  const id = await createEvent(page, { name, capacity: 2, price: '100,00' })
  const url = `/organizador/eventos/${id}`
  await logout(page)

  await login(page, ORG_B)
  await page.goto('/organizador')
  await expect(page.getByText(name)).toHaveCount(0)
  await page.goto(url)
  await expect(page.getByRole('heading', { name: 'Evento não encontrado' })).toBeVisible()
  await expect(page.getByText(name)).toHaveCount(0)
  await logout(page)

  await login(page, PARTICIPANT)
  await page.goto(url)
  await expect(page.getByRole('heading', { name: 'Acesso restrito' })).toBeVisible()
  await expect(page.getByText(name)).toHaveCount(0)
  await logout(page)

  await page.goto(url)
  await expect(page).toHaveURL(/\/entrar/)
  await expect(page.getByText(name)).toHaveCount(0)
})
