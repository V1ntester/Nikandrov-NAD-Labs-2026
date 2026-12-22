"""Populate the catalog with at least 120,000 synthetic published SMRs."""
import asyncio
import secrets

from sqlalchemy import text

from db.session import async_session_maker, engine

TARGET = 120_000
SEED_USER = "smr_index_demo"


async def seed() -> None:
    async with async_session_maker() as db:
        async with db.begin():
            await db.execute(text("SELECT pg_advisory_xact_lock(720120)"))
            await db.execute(text("""
                INSERT INTO users (username, password_hash)
                VALUES (:username, :password)
                ON CONFLICT (username) DO UPDATE SET password_hash = EXCLUDED.password_hash
                WHERE users.password_hash = '!'
            """), {"username": SEED_USER, "password": secrets.token_urlsafe(32)})
            owner = await db.scalar(text(
                "SELECT id FROM users WHERE username = :username"
            ), {"username": SEED_USER})
            count = await db.scalar(text("""
                SELECT count(*) FROM smrs WHERE creator_id = :owner
                  AND status = 'formed'
            """), {"owner": owner})
            missing = max(0, TARGET - count)
            await db.execute(text("""
                INSERT INTO smrs
                    (id, name, description, thermal_power, electrical_power,
                     status, creator_id, formed_at)
                SELECT id, 'Демо SMR ' || id,
                       'Синтетическая запись для демонстрации индексов',
                       power, power / 3, 'formed', :owner, now()
                FROM (
                    SELECT nextval(pg_get_serial_sequence('smrs', 'id')) AS id,
                           100 + floor(random() * 401)::integer AS power
                    FROM generate_series(1, :missing)
                ) AS generated
            """), {"owner": owner, "missing": missing})
            await db.execute(text("ANALYZE smrs"))
        total = await db.scalar(text("SELECT count(*) FROM smrs WHERE status = 'formed'"))
        print(f"Added {missing} SMRs; published total: {total}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
