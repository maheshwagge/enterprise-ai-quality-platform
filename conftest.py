from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from banking_ai.main import create_app


@pytest.fixture(scope="session")
def api_client() -> Iterator[TestClient]:

    application = create_app()

    with TestClient(application) as client:
        yield client
