from sqlalchemy import select, func, exists, or_, literal
from sqlalchemy.ext.asyncio import AsyncSession

from models.smr import Smr
from models.like import Like


class SmrRepository:
    def __init__(
        self,
        db: AsyncSession
    ):
        self.db = db

    def _likes_count_subquery(self):
        return (
            select(func.count())
            .select_from(Like)
            .where(Like.smr_id == Smr.id)
            .correlate(Smr)
            .scalar_subquery()
        )

    def _is_liked_subquery(self, user_id: int | None):
        if user_id is None:
            return None
        return (
            exists()
            .where(Like.smr_id == Smr.id)
            .where(Like.user_id == user_id)
            .correlate(Smr)
        )

    async def add(
        self,
        smr: Smr
    ) -> Smr:
        self.db.add(smr)
        await self.db.flush()
        await self.db.refresh(smr)
        return smr

    async def update(
        self,
        smr: Smr
    ) -> Smr:
        await self.db.flush()
        await self.db.refresh(smr)
        return smr

    async def get_formed_with_filters(
        self,
        filter_min: int | None,
        filter_max: int | None,
        user_id: int | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[Smr], int]:
        likes_count = self._likes_count_subquery().label("likes_count")
        is_liked_expr = self._is_liked_subquery(user_id)

        stmt = select(Smr, likes_count)
        if is_liked_expr is not None:
            stmt = stmt.add_columns(is_liked_expr.label("is_liked"))

        filters = [Smr.status == literal("formed", literal_execute=True)]
        if filter_min is not None:
            filters.append(Smr.thermal_power >= filter_min)
        if filter_max is not None:
            filters.append(Smr.thermal_power <= filter_max)

        stmt = stmt.where(*filters)
        total = await self.db.scalar(select(func.count()).select_from(Smr).where(*filters))
        stmt = stmt.order_by(Smr.thermal_power, Smr.id).limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        rows = result.all()

        out = []
        for row in rows:
            smr = row[0]
            smr.likes_count = row[1] or 0
            smr.is_liked = bool(row[2]) if user_id is not None else False
            out.append(smr)
        return out, total or 0

    async def get_random_ids(self, limit: int, exclude: list[int]) -> list[int]:
        stmt = select(Smr.id).where(Smr.status == "formed")
        if exclude:
            stmt = stmt.where(Smr.id.not_in(exclude))
        result = await self.db.scalars(stmt.order_by(func.random()).limit(limit))
        return list(result)

    async def get_by_id(
        self,
        smr_id: int,
        user_id: int | None = None,
    ) -> Smr | None:
        likes_count = self._likes_count_subquery().label("likes_count")
        is_liked_expr = self._is_liked_subquery(user_id)

        stmt = select(Smr, likes_count)
        if is_liked_expr is not None:
            stmt = stmt.add_columns(is_liked_expr.label("is_liked"))
        visible = Smr.status == "formed"
        if user_id is not None:
            visible = or_(visible, (Smr.status == "draft") & (Smr.creator_id == user_id))
        stmt = stmt.where(Smr.id == smr_id, visible)

        result = await self.db.execute(stmt)
        row = result.first()
        if row is None:
            return None

        smr = row[0]
        smr.likes_count = row[1] or 0
        smr.is_liked = bool(row[2]) if user_id is not None else False
        return smr

    async def get_next_by_id(
        self,
        smr_id: int,
        user_id: int | None = None,
    ) -> Smr | None:
        likes_count = self._likes_count_subquery().label("likes_count")
        is_liked_expr = self._is_liked_subquery(user_id)

        stmt = select(Smr, likes_count)
        if is_liked_expr is not None:
            stmt = stmt.add_columns(is_liked_expr.label("is_liked"))
        stmt = stmt.where(Smr.status == "formed").order_by(Smr.id).limit(1)
        result = await self.db.execute(stmt.where(Smr.id > smr_id))
        row = result.one_or_none()
        if row is None:
            result = await self.db.execute(stmt)
            row = result.one_or_none()
        if row is None:
            return None

        smr = row[0]
        smr.likes_count = row[1] or 0
        smr.is_liked = bool(row[2]) if user_id is not None else False
        return smr

    async def get_draft(
        self,
        creator_id: int
    ) -> Smr | None:
        stmt = (
            select(Smr)
            .where(Smr.creator_id == creator_id)
            .where(Smr.status == "draft")
        )

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_owned(
        self,
        smr_id: int,
        creator_id: int
    ) -> Smr | None:
        stmt = (
            select(Smr)
            .where(Smr.id == smr_id)
            .where(Smr.creator_id == creator_id)
        )

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
