from datetime import datetime
from pathlib import Path
from sqlalchemy import Boolean, DateTime, Float, Integer, String, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from infra_monitor.models import CheckResult

class Base(DeclarativeBase):
    pass

class CheckRecord(Base):
    __tablename__ = "check_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_name: Mapped[str] = mapped_column(String(120), index=True)
    is_healthy: Mapped[bool] = mapped_column(Boolean, index=True)
    latency_ms: Mapped[float] = mapped_column(Float)
    details: Mapped[str] = mapped_column(String(500))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

def create_engine_and_session(database_url: str) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    if database_url.startswith("sqlite"):
        db_path = database_url.split("///")[-1]
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    engine = create_async_engine(database_url, echo=False)
    return engine, async_sessionmaker(engine, expire_on_commit=False)

async def init_db(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def save_check_results(session_factory: async_sessionmaker[AsyncSession], results: list[CheckResult]) -> None:
    if not results:
        return
    records = [CheckRecord(target_name=r.target_name, is_healthy=r.is_healthy, latency_ms=r.latency_ms, details=r.details, checked_at=r.checked_at) for r in results]
    async with session_factory() as session:
        session.add_all(records)
        await session.commit()

async def get_recent_failures(session_factory: async_sessionmaker[AsyncSession], limit: int = 10) -> list[CheckRecord]:
    stmt = select(CheckRecord).where(CheckRecord.is_healthy.is_(False)).order_by(CheckRecord.checked_at.desc()).limit(limit)
    async with session_factory() as session:
        return list((await session.execute(stmt)).scalars().all())
