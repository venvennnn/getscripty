from helpers import auth, login

from scripty_api.emailer import outbox


def test_magic_link_is_single_use_and_logout_revokes_session(client):
    token = login(client)
    me = client.get("/v1/me", headers=auth(token))
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "ada@example.com"
    assert me.json()["workspaces"][0]["role"] == "owner"
    assert me.json()["workspaces"][0]["name"] == "Personal"
    assert me.json()["workspaces"][0]["training_opt_in"] is False

    raw = outbox.messages[-1].url.split("token=")[1]
    again = client.post("/v1/auth/verify", json={"token": raw})
    assert again.status_code == 400

    logged_out = client.post("/v1/auth/logout", headers=auth(token))
    assert logged_out.status_code == 204
    denied = client.get("/v1/me", headers=auth(token))
    assert denied.status_code == 401


def test_sign_in_is_rate_limited(client):
    for _ in range(5):
        response = client.post("/v1/auth/request", json={"email": "ada@example.com"})
        assert response.status_code == 202
    blocked = client.post("/v1/auth/request", json={"email": "ada@example.com"})
    assert blocked.status_code == 429


def test_projects_are_scoped_to_the_workspace(client):
    ada = login(client, "ada@example.com")
    created = client.post("/v1/projects", json={"name": "Launch"}, headers=auth(ada))
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]

    bea = login(client, "bea@example.com")
    hidden = client.get(f"/v1/projects/{project_id}", headers=auth(bea))
    assert hidden.status_code == 404
    own = client.get("/v1/projects", headers=auth(bea))
    assert own.status_code == 200
    assert own.json() == []
