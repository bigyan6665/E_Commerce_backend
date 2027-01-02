# ===================================== test functions ==========================================
def test_login_success(client, test_user):
    response = client.post(
        "/auth/login/",
        json={"email": test_user.email, "password": "test-password"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Logged in successfully"
    assert response.json()["success"] == True
    assert response.json()["content"]["access_token"] is not None
# =====================================================================================