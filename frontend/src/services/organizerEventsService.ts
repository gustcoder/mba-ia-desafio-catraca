import { ApiError } from '@/http/client'
import { organizerEventsRepository, type EventPayload, type EventStatus } from '@/repositories/organizerEventsRepository'

const MESSAGES: Record<string, string> = {
  starts_at_in_past: 'A data de início precisa estar no futuro.',
  capacity_below_occupied: 'A lotação não pode ficar menor que as vagas já ocupadas.',
  event_cancelled: 'Evento cancelado não pode ser alterado.',
  already_published: 'O evento já está publicado.',
  event_not_published: 'Só eventos publicados podem ser cancelados.',
  event_not_found: 'Evento não encontrado.',
  invalid_request: 'Confira os campos do evento.',
}

export const STATUS_LABEL: Record<EventStatus, string> = {
  draft: 'rascunho',
  published: 'publicado',
  cancelled: 'cancelado',
}

export function eventErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return MESSAGES[error.code] ?? 'Não foi possível concluir a operação.'
  return 'Falha de comunicação com o servidor.'
}

export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 403)
}

export const organizerEventsService = {
  list: () => organizerEventsRepository.list(),
  get: (id: string) => organizerEventsRepository.get(id),
  create: (payload: EventPayload) => organizerEventsRepository.create(payload),
  update: (id: string, payload: EventPayload) => organizerEventsRepository.update(id, payload),
  publish: (id: string) => organizerEventsRepository.publish(id),
  cancel: (id: string) => organizerEventsRepository.cancel(id),
}
