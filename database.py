from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_scoped_session
from sqlalchemy.orm import sessionmaker
from config import DATABASE_URL

async_session_local = sessionmaker(
    asyncio.create_async_engine(DATABASE_URL, echo=False),
    expire_on_commit=False,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
)

async def get_db():
    """Dependency to get a database session"""
    async with async_session_local() as session:
        try:
            yield session
        finally:
            await session.close()
