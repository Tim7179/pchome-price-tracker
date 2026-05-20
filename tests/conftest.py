import os
from typing import Generator

import pytest
from dotenv import load_dotenv
from prisma import Prisma

load_dotenv()


@pytest.fixture
def db_client() -> Generator[Prisma, None, None]:
    """Connect to test DB, truncate all tables, yield client, disconnect."""
    test_url = os.environ.get("TEST_DATABASE_URL")
    assert test_url, "TEST_DATABASE_URL must be set in .env"
    os.environ["DATABASE_URL"] = test_url

    client = Prisma()
    client.connect()

    client.execute_raw('TRUNCATE TABLE "PriceAlert" CASCADE')
    client.execute_raw('TRUNCATE TABLE "PriceSnapshot" CASCADE')
    client.execute_raw('TRUNCATE TABLE "TrackedProduct" CASCADE')
    client.execute_raw('TRUNCATE TABLE "UpcomingProduct" CASCADE')
    client.execute_raw('TRUNCATE TABLE "Product" CASCADE')
    client.execute_raw('TRUNCATE TABLE "CrawlLog" CASCADE')

    yield client

    client.disconnect()
