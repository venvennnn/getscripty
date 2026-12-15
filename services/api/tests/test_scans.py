import hashlib
from urllib.parse import urlparse

from helpers import auth, login
from sqlalchemy import func, select

from scripty_api.db.models import Flag
from scripty_api.db.session import session_scope


def test_scan_reports_unimplemented_stages_and_writes_no_flags(client):
    token = login(client)
    headers = auth(token)
    project = client.post("/v1/projects", json={"name": "Launch"}, headers=headers)
    assert project.status_code == 201, project.text
    payload = b"not-a-real-video"
    signed = client.post(
        "/v1/uploads/sign",
        json={
            "filename": "spot.mp4",
            "content_type": "video/mp4",
            "kind": "video",
            "byte_size": len(payload),
        },
        headers=headers,
    )
    assert signed.status_code == 200, signed.text
    body = signed.json()
    path = urlparse(body["upload_url"]).path
    uploaded = client.put(path, content=payload, headers=body["headers"])
    assert uploaded.status_code == 204, uploaded.text
    asset = client.post(
        "/v1/assets",
        json={
            "storage_key": body["storage_key"],
            "kind": "video",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "filename": "spot.mp4",
            "content_type": "video/mp4",
            "byte_size": len(payload),
        },
        headers=headers,
    )
    assert asset.status_code == 201, asset.text
    assert asset.json()["sha256_verified"] is True
    video = client.post(
        "/v1/videos",
        json={
            "project_id": project.json()["id"],
            "asset_id": asset.json()["id"],
            "destinations": ["meta"],
        },
        headers=headers,
    )
    assert video.status_code == 201, video.text
    assert video.json()["duration_ms"] is None
    assert video.json()["width"] is None
    scan = client.post(
        "/v1/scans",
        json={
            "video_id": video.json()["id"],
            "layers": ["A", "B", "C", "D", "E"],
            "generator_target": "veo",
        },
        headers=headers,
    )
    assert scan.status_code == 201, scan.text
    data = scan.json()
    assert data["status"] == "finished"
    assert data["verdict"] is None
    assert data["cost_estimate"] is None
    assert data["flags"] == []
    assert "not implemented" in data["summary"].lower()
    assert "no flags" in data["summary"].lower()
    assert [stage["status"] for stage in data["stages"]] == ["not_implemented"] * 7
    assert all(stage["model_versions"]["implementation"] == "none" for stage in data["stages"])
    assert all(stage["reused"] is False for stage in data["stages"])
    assert data["generator"]["template_unverified"] is True
    assert data["destinations"][0]["unverified"] is True
    assert data["preflight_note"] == "Platform pre-flight did not run."
    assert data["video"]["duration_ms"] is None

    with session_scope() as db:
        count = db.scalar(select(func.count()).select_from(Flag))
    assert count == 0

    again = client.post(
        "/v1/scans",
        json={
            "video_id": video.json()["id"],
            "layers": ["A", "B", "C", "D", "E"],
            "generator_target": "veo",
        },
        headers=headers,
    )
    assert again.status_code == 201, again.text
    reused = again.json()
    assert reused["status"] == "finished"
    assert all(stage["reused"] is True for stage in reused["stages"])
    assert reused["flags"] == []


def test_bad_checksum_is_rejected(client):
    token = login(client)
    headers = auth(token)
    payload = b"abcdef"
    signed = client.post(
        "/v1/uploads/sign",
        json={
            "filename": "spot.mp4",
            "content_type": "video/mp4",
            "kind": "video",
            "byte_size": len(payload),
        },
        headers=headers,
    )
    body = signed.json()
    client.put(urlparse(body["upload_url"]).path, content=payload, headers=body["headers"])
    asset = client.post(
        "/v1/assets",
        json={
            "storage_key": body["storage_key"],
            "kind": "video",
            "sha256": "0" * 64,
            "filename": "spot.mp4",
            "content_type": "video/mp4",
            "byte_size": len(payload),
        },
        headers=headers,
    )
    assert asset.status_code == 400
    assert "Checksum" in asset.json()["detail"]


def test_unknown_destination_is_rejected(client):
    token = login(client)
    headers = auth(token)
    project = client.post("/v1/projects", json={"name": "Launch"}, headers=headers)
    payload = b"abcdef"
    signed = client.post(
        "/v1/uploads/sign",
        json={
            "filename": "spot.mp4",
            "content_type": "video/mp4",
            "kind": "video",
            "byte_size": len(payload),
        },
        headers=headers,
    )
    body = signed.json()
    client.put(urlparse(body["upload_url"]).path, content=payload, headers=body["headers"])
    asset = client.post(
        "/v1/assets",
        json={
            "storage_key": body["storage_key"],
            "kind": "video",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "filename": "spot.mp4",
            "content_type": "video/mp4",
            "byte_size": len(payload),
        },
        headers=headers,
    )
    video = client.post(
        "/v1/videos",
        json={
            "project_id": project.json()["id"],
            "asset_id": asset.json()["id"],
            "destinations": ["not-a-platform"],
        },
        headers=headers,
    )
    assert video.status_code == 400
