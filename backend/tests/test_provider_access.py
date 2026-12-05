"""Authentication, workspace-isolation, and provider-config API coverage."""

from fastapi.testclient import TestClient


def register(client: TestClient, email: str, workspace_name: str) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "display_name": email.split("@")[0],
            "password": "correct-horse-battery-staple",
            "workspace_name": workspace_name,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_administrator_can_manage_provider_without_exposing_credentials(client: TestClient) -> None:
    registration = register(client, "admin@example.test", "Finance")
    token = registration["access_token"]
    workspace = client.get("/api/v1/workspaces", headers=bearer(token)).json()[0]

    create_response = client.post(
        f"/api/v1/workspaces/{workspace['id']}/providers",
        headers=bearer(token),
        json={
            "name": "Demo Bank",
            "provider_type": "mock_bank",
            "configuration": {"region": "eu"},
            "credentials": {"api_key": "do-not-return-this"},
        },
    )

    assert create_response.status_code == 201, create_response.text
    created = create_response.json()
    assert created["name"] == "Demo Bank"
    assert "credentials" not in created

    list_response = client.get(
        f"/api/v1/workspaces/{workspace['id']}/providers",
        headers=bearer(token),
    )
    assert list_response.status_code == 200
    assert list_response.json() == [created]


def test_workspace_member_cannot_manage_provider_configuration(client: TestClient) -> None:
    admin = register(client, "admin@example.test", "Finance")
    analyst = register(client, "analyst@example.test", "Personal")
    admin_token = admin["access_token"]
    analyst_token = analyst["access_token"]
    workspace = client.get("/api/v1/workspaces", headers=bearer(admin_token)).json()[0]

    add_member_response = client.post(
        f"/api/v1/workspaces/{workspace['id']}/members",
        headers=bearer(admin_token),
        json={"email": "analyst@example.test", "role": "analyst"},
    )
    assert add_member_response.status_code == 201, add_member_response.text

    create_response = client.post(
        f"/api/v1/workspaces/{workspace['id']}/providers",
        headers=bearer(analyst_token),
        json={"name": "Unauthorized", "provider_type": "mock_bank"},
    )
    assert create_response.status_code == 403


def test_non_member_cannot_list_other_workspace_providers(client: TestClient) -> None:
    first_user = register(client, "first@example.test", "Finance")
    second_user = register(client, "second@example.test", "Other")
    first_token = first_user["access_token"]
    second_token = second_user["access_token"]
    workspace = client.get("/api/v1/workspaces", headers=bearer(first_token)).json()[0]

    response = client.get(
        f"/api/v1/workspaces/{workspace['id']}/providers",
        headers=bearer(second_token),
    )
    assert response.status_code == 403
