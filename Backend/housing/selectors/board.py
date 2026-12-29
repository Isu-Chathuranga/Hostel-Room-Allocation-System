from .availability import balance, room_balances, summarize


def board(*, hostel_id=None, floor=None, status=None, q=""):
    scope = room_balances()
    if hostel_id is not None:
        scope = scope.filter(hostel_id=hostel_id)
    if floor is not None:
        scope = scope.filter(floor=floor)
    rooms = list(scope)
    meta = summarize(rooms)
    needle = q.strip().casefold()
    rows = [balance(room) for room in rooms if needle in room.number.casefold()]
    if status is not None:
        rows = [row for row in rows if row["status"] == status]
    return meta, rows
