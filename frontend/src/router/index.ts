import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import type { Role } from '@/repositories/authRepository'
import { resolveAccess } from '@/services/accessService'
import { useSessionStore } from '@/stores/session'

declare module 'vue-router' {
  interface RouteMeta {
    role?: Role
  }
}

export const routes: RouteRecordRaw[] = [
  { path: '/', name: 'storefront', component: () => import('@/views/StorefrontView.vue') },
  { path: '/eventos/:id', name: 'event', component: () => import('@/views/EventDetailView.vue') },
  {
    path: '/meus-ingressos',
    name: 'my-tickets',
    component: () => import('@/views/MyTicketsView.vue'),
    meta: { role: 'participant' },
  },
  { path: '/entrar', name: 'login', component: () => import('@/views/LoginView.vue') },
  { path: '/cadastro', name: 'signup', component: () => import('@/views/SignupView.vue') },
  {
    path: '/organizador',
    name: 'organizer',
    component: () => import('@/views/OrganizerHomeView.vue'),
    meta: { role: 'organizer' },
  },
  {
    path: '/organizador/eventos/novo',
    name: 'organizer-event-new',
    component: () => import('@/views/OrganizerEventNewView.vue'),
    meta: { role: 'organizer' },
  },
  {
    path: '/organizador/eventos/:id',
    name: 'organizer-event',
    component: () => import('@/views/OrganizerEventManageView.vue'),
    meta: { role: 'organizer' },
  },
  { path: '/acesso-restrito', name: 'forbidden', component: () => import('@/views/ForbiddenView.vue') },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFoundView.vue') },
]

export const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const session = useSessionStore()
  await session.load()
  const access = resolveAccess(to.meta.role, session.user)
  if (access === 'login') return { name: 'login', query: { next: to.fullPath } }
  if (access === 'forbidden') return { name: 'forbidden' }
  return true
})
