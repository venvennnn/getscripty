from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from scripty_api.emailer import outbox


def login(client: TestClient, email: str = "ada@example.com") -> str:
    response = client.post("/v1/auth/request", json={"email": email})
    assert response.status_code == 202, response.text
    assert "dev_magic_link" not in response.json()
    url = outbox.messages[-1].url
    token = parse_qs(urlparse(url).query)["token"][0]
    verified = client.post("/v1/auth/verify", json={"token": token})
    assert verified.status_code == 200, verified.text
    body = verified.json()
    assert body["token_type"] == "bearer"
    return str(body["token"])


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
