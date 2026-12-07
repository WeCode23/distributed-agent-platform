
import asyncio

import asyncpg
from sqlalchemy.engine import make_url

from daep_platform.config import get_settings


async def main():
    url = make_url(get_settings().database_url)

    for ssl_setting in (None, False):
        try:
            connection = await asyncpg.connect(
                host=url.host,
                port=url.port,
                user=url.username,
                password=url.password,
                database=url.database,
                ssl=ssl_setting,
                timeout=5,
            )
            result = await connection.fetchval("SELECT 1")
            print(f"SSL={ssl_setting}: SUCCESS, result={result}")
            await connection.close()
        except Exception as exc:
            print(f"SSL={ssl_setting}: FAILED, {type(exc).__name__}: {exc}")


asyncio.run(main())
