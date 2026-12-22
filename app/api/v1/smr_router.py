from typing import Annotated
from fastapi import APIRouter, Depends, File, UploadFile, Form, HTTPException, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from api.v1.dependencies import CurrentUser, CurrentUserOptional
from db.session import get_db
from db.redis import get_redis
from redis.asyncio import Redis
from services.feed_service import FeedService, feed_key
from services.smr_service import SmrService
from storage.service import upload_file
from schemas.smr import (
    SmrCreate,
    SmrPublish,
    SmrLike,
    SmrListItem,
    SmrListResponse,
    SmrFeedResponse,
)


smr_router = APIRouter()


def get_smr_service(
    db: AsyncSession = Depends(get_db)
) -> SmrService:
    return SmrService(db)


SmrServiceDep = Annotated[SmrService, Depends(get_smr_service)]


def _to_item(smr, user_id: int | None) -> SmrListItem:
    item = SmrListItem.from_smr(smr, user_id)
    item.is_owner = user_id is not None and smr.creator_id == user_id
    return item


@smr_router.get(
    "/smrs",
    response_model=SmrListResponse,
    summary="Получить список SMR с фильтрацией по тепловой мощности",
    tags=["SMR"],
)
async def get_smrs(
    service: SmrServiceDep,
    current_user: CurrentUserOptional,
    filter_min: int | None = None,
    filter_max: int | None = None,
    page: int = Query(1, ge=1, le=1_000_000_000),
    limit: int = Query(10, ge=1, le=100),
):
    user_id = current_user.id if current_user is not None else None
    if filter_min is not None and filter_max is not None and filter_min > filter_max:
        raise HTTPException(422, "filter_min must not exceed filter_max")
    smrs, total = await service.get_all(filter_min, filter_max, user_id, limit, (page - 1) * limit)
    return SmrListResponse(
        smrs=[_to_item(s, user_id) for s in smrs], total=total, page=page, limit=limit
    )


@smr_router.get(
    "/smrs/feed",
    response_model=SmrFeedResponse,
    summary="Получить текущую или следующую карточку сессионной ленты",
    tags=["SMR"],
)
async def get_feed(
    request: Request,
    response: Response,
    service: SmrServiceDep,
    current_user: CurrentUserOptional,
    redis_client: Annotated[Redis, Depends(get_redis)],
    position: int | None = Query(None, ge=1),
):
    user_id = current_user.id if current_user is not None else None
    key = feed_key(request, response, user_id)
    response.headers["Cache-Control"] = "no-store"
    feed = FeedService(redis_client, service.smr_repo)
    smr, number, size = await feed.get_card(key, position, user_id)
    return SmrFeedResponse(
        smr=_to_item(smr, user_id) if smr is not None else None,
        position=number,
        batch_size=size,
    )


@smr_router.get(
    "/smrs/draft",
    summary="Получить черновик текущего пользователя",
    tags=["SMR"],
)
async def get_draft(
    service: SmrServiceDep,
    current_user: CurrentUser,
):
    smr = await service.get_draft(current_user.id)
    if smr is None:
        raise HTTPException(404)
    return smr


@smr_router.get(
    "/smrs/{smr_id}",
    response_model=SmrListItem,
    summary="Получить SMR по ID",
    tags=["SMR"],
)
async def get_smr(
    service: SmrServiceDep,
    current_user: CurrentUserOptional,
    smr_id: int,
    select_next: bool = False
):
    user_id = current_user.id if current_user is not None else None
    smr = await (service.get_next_by_id(smr_id, user_id) if select_next
                 else service.get_by_id(smr_id, user_id))
    if smr is None:
        raise HTTPException(404)
    return _to_item(smr, user_id)


@smr_router.post(
    "/smrs",
    response_model=SmrListItem,
    summary="Создать новый SMR с изображением и видео",
    tags=["SMR"],
)
async def create_smr(
    service: SmrServiceDep,
    current_user: CurrentUser,
    name: str = Form(...),
    image: UploadFile | None = File(None),
    video: UploadFile | None = File(None),
):
    image_url = None
    video_url = None

    if image:
        image_url = await upload_file(
            image,
            "smrs/images",
        )

    if video:
        video_url = await upload_file(
            video,
            "smrs/videos",
        )

    smr = SmrCreate(name=name)

    smr = await service.create(smr, current_user.id, image_url, video_url)
    return _to_item(smr, current_user.id)


@smr_router.put(
    "/smrs/draft/publish",
    response_model=SmrListItem,
    summary="Опубликовать черновик SMR",
    tags=["SMR"],
)
async def publish_smr(
    service: SmrServiceDep,
    current_user: CurrentUser,
    payload: SmrPublish
):
    smr = await service.publish(payload, current_user.id)
    if smr is None:
        raise HTTPException(404)
    return _to_item(smr, current_user.id)


@smr_router.delete(
    "/smrs/{smr_id}",
    summary="Удалить SMR по ID",
    tags=["SMR"],
)
async def delete_smr(
    service: SmrServiceDep,
    current_user: CurrentUser,
    smr_id: int,
):
    smr = await service.delete(smr_id, current_user.id)
    if smr is None:
        raise HTTPException(404)
    return smr


@smr_router.post(
    "/smrs/{smr_id}/like",
    summary="Поставить или убрать лайк SMR",
    tags=["SMR"],
)
async def like_smr(
    service: SmrServiceDep,
    current_user: CurrentUser,
    smr_id: int,
    payload: SmrLike
):
    result = await (service.like(current_user.id, smr_id) if payload.action
                    else service.unlike(current_user.id, smr_id))
    if result is None:
        raise HTTPException(404)
    return result
