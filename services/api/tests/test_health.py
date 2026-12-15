def test_health_reports_live_dependencies(client):
    response = client.get("/health")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["database"] == "ok"
    assert body["redis"] == "ok"
    assert body["storage"] == "ok"
    assert body["status"] == "ok"


def test_training_opt_in_is_stored(client):
    from helpers import auth, login

    token = login(client)
    headers = auth(token)
    workspace_id = client.get("/v1/me", headers=headers).json()["workspaces"][0]["id"]
    updated = client.patch(
        f"/v1/workspaces/{workspace_id}",
        json={"training_opt_in": True, "name": "Studio"},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["training_opt_in"] is True
    assert updated.json()["name"] == "Studio"
    again = client.get("/v1/me", headers=headers)
    assert again.json()["workspaces"][0]["training_opt_in"] is True
