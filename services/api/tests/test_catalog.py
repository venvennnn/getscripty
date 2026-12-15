from pathlib import Path

from scripty_api.catalog import load_catalog
from scripty_api.settings import Settings, include_dev_magic_link

REPO = Path(__file__).resolve().parents[3]


def test_shipped_rules_are_unverified_and_thresholds_are_not_calibrated():
    catalog = load_catalog(REPO / "config")
    assert catalog.platforms
    assert catalog.generators
    for platform in catalog.platforms:
        assert platform.last_verified is None
        assert platform.unverified is True
        for rule in platform.rules:
            assert rule.last_verified is None
            assert rule.value is None
            assert rule.unverified is True
            assert rule.checkable is False
    for generator in catalog.generators:
        assert generator.unverified is True
        for template in generator.templates:
            assert template.body is None
            assert template.last_verified is None
    assert catalog.thresholds_calibrated is False
    assert catalog.thresholds["eval_run_id"] is None
    assert all(layer.implemented is False for layer in catalog.layers)


def test_dev_magic_link_is_not_returned_outside_development_console():
    development = Settings(
        environment="development",
        email_backend="console",
        jwt_secret="x" * 32,
    )
    production = Settings(
        environment="production",
        email_backend="smtp",
        jwt_secret="x" * 32,
        storage_backend="s3",
        cookie_secure=True,
        smtp_host="smtp.example",
        s3_access_key="local",
        s3_secret_key="local",
    )
    assert include_dev_magic_link(development) is True
    assert include_dev_magic_link(production) is False


def test_production_settings_refuse_an_open_mailer():
    settings = Settings(
        environment="production",
        email_backend="console",
        jwt_secret="x" * 32,
        storage_backend="filesystem",
        cookie_secure=False,
    )
    try:
        settings.check_production()
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("production settings were accepted")
    assert "EMAIL_BACKEND" in message
    assert "STORAGE_BACKEND" in message


def test_catalog_endpoint_requires_auth_and_marks_rules_unverified(client):
    denied = client.get("/v1/config/platforms")
    assert denied.status_code == 401
    from helpers import auth, login

    token = login(client)
    listed = client.get("/v1/config/platforms", headers=auth(token))
    assert listed.status_code == 200
    body = listed.json()
    assert body
    assert all(item["unverified"] is True for item in body)
    thresholds = client.get("/v1/config/thresholds", headers=auth(token))
    assert thresholds.status_code == 200
    assert thresholds.json()["calibrated"] is False
    assert thresholds.json()["eval_run_id"] is None
