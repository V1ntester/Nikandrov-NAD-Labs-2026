from uuid import UUID, uuid4

from fastapi import Request, Response
from redis.asyncio import Redis
from redis.exceptions import WatchError

from repositories.smr_repo import SmrRepository
from services.session_service import SESSION_TTL

BATCH_SIZE = 100
GUEST_COOKIE = "feed_session_id"


def feed_key(request: Request, response: Response, user_id: int | None) -> str:
    if user_id is not None:
        return f"feed:user:{user_id}:{request.cookies['session_id']}"

    token = request.cookies.get(GUEST_COOKIE)
    try:
        token = UUID(token).hex if token else None
    except ValueError:
        token = None
    if token is None:
        token = uuid4().hex
    response.set_cookie(
        GUEST_COOKIE, token, max_age=SESSION_TTL, httponly=True,
        samesite="lax", secure=request.url.scheme == "https",
    )
    return f"feed:guest:{token}"


class FeedService:
    def __init__(self, redis: Redis, repo: SmrRepository):
        self.redis = redis
        self.repo = repo

    async def get_card(self, key: str, position: int | None, user_id: int | None):
        cursor_key = f"{key}:position"
        # WATCH makes retries and concurrent requests for the same position idempotent.
        while True:
            try:
                async with self.redis.pipeline() as pipe:
                    await pipe.watch(key, cursor_key)
                    batch = await pipe.zrange(key, 0, -1, withscores=True)
                    current = int(await pipe.get(cursor_key) or 1)
                    number = current + 1 if position == current + 1 else current
                    replace = False

                    if not batch or number > int(batch[-1][1]):
                        previous = [int(member) for member, _ in batch]
                        ids = await self.repo.get_random_ids(BATCH_SIZE, previous)
                        if len(ids) < BATCH_SIZE and previous:
                            # Small catalogs can reuse cards from earlier batches.
                            ids += await self.repo.get_random_ids(BATCH_SIZE - len(ids), ids)
                        batch = [(str(smr_id), number + index) for index, smr_id in enumerate(ids)]
                        replace = True

                    smr = None
                    for member, score in batch:
                        if int(score) < number:
                            continue
                        candidate = await self.repo.get_by_id(int(member), user_id)
                        if candidate is not None and candidate.status == "formed":
                            smr = candidate
                            number = int(score)
                            break
                    if smr is None and batch:
                        # All remaining cards were deleted. A subsequent call can regenerate.
                        number = int(batch[-1][1])

                    pipe.multi()
                    if replace:
                        pipe.delete(key)
                        if batch:
                            pipe.zadd(key, dict(batch))
                    pipe.expire(key, SESSION_TTL)
                    pipe.set(cursor_key, number, ex=SESSION_TTL)
                    await pipe.execute()
                    return smr, number, len(batch)
            except WatchError:
                continue
