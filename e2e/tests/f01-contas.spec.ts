import { expect, test } from '@playwright/test'
import { login, logout, ORG_A, PARTICIPANT, unique } from './support'

test('F01: cadastro, saída e entrada de participante pela interface', async ({ page }) => {
  const email = `${unique('p').replace(' ', '')}@example.com`
  await page.goto('/cadastro')
  await page.getByPlaceholder('Nome').fill('Pessoa Teste')
  await page.getByPlaceholder('E-mail').fill(email)
  await page.getByPlaceholder('Senha').fill('segredo1')
  await page.getByRole('button', { name: 'Criar' }).click()
  await expect(page.getByTestId('current-user')).toHaveText('Pessoa Teste')
  await logout(page)
  await login(page, email, 'segredo1')
  await expect(page.getByTestId('current-user')).toHaveText('Pessoa Teste')
})

test('F01: visitante e participante não acessam a área de organizador', async ({ page }) => {
  await page.goto('/organizador')
  await expect(page).toHaveURL(/\/entrar\?next=/)
  await login(page, PARTICIPANT)
  await page.goto('/organizador')
  await expect(page.getByRole('heading', { name: 'Acesso restrito' })).toBeVisible()
  await expect(page.getByText('Meus eventos', { exact: true })).toHaveCount(0)
})

test('F01: organizador da seed entra na área de organizador', async ({ page }) => {
  await login(page, ORG_A)
  await page.goto('/organizador')
  await expect(page.getByRole('heading', { name: 'Meus eventos' })).toBeVisible()
})
