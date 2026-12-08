from app.models.event import EVENT_CANCELLED, Event


def available_seats(event: Event, occupied: int) -> int:
    """R05: disponíveis = lotação − ocupadas; evento cancelado tem 0."""
    if event.status == EVENT_CANCELLED:
        return 0
    return max(event.capacity - occupied, 0)
