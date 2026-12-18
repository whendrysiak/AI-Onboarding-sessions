import json
from io import BytesIO
from urllib.error import HTTPError

import pytest

import app as app_module


@pytest.fixture
def client():
    app = app_module.create_app({"TESTING": True})
    return app.test_client()


def wttr_payload():
    return {
        "current_condition": [{
            "weatherDesc": [{"value": "Partly cloudy"}],
            "weatherIconUrl": [{"value": "https://cdn.example/cloudy.png"}],
            "temp_C": "19",
            "FeelsLikeC": "18",
            "humidity": "62",
            "windspeedKmph": "12",
        }],
        "nearest_area": [{
            "areaName": [{"value": "Warsaw"}],
            "country": [{"value": "Poland"}],
        }],
    }


def test_root_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Current Weather" in response.data


def test_blank_city(client):
    response = client.post("/", data={"city": "   "})
    assert b"Please enter a city name." in response.data


def test_successful_lookup(client, monkeypatch):
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(wttr_payload()).encode("utf-8")

    monkeypatch.setattr(app_module, "urlopen", lambda *args, **kwargs: Response())

    response = client.post("/", data={"city": "Warsaw"})
    assert b"Warsaw, Poland" in response.data
    assert b"19&deg;C" in response.data
    assert b"https://cdn.example/cloudy.png" in response.data


def test_city_not_found(client, monkeypatch):
    monkeypatch.setattr(
        app_module,
        "urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            HTTPError("https://wttr.in", 404, "Not Found", {}, BytesIO())
        ),
    )

    response = client.post("/", data={"city": "NoSuchPlace123"})
    assert b"City not found. Check the spelling and try again." in response.data
