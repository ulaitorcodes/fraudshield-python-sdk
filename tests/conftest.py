import pytest
import requests_mock

from fraudshield import Client

BASE_URL = "https://skunk-major-lemming.ngrok-free.app/api/v1"


@pytest.fixture
def mock_api():
    with requests_mock.Mocker() as m:
        yield m


@pytest.fixture
def client():
    return Client(api_key="fs_test_123", base_url=BASE_URL, max_retries=0)
