"""Global error format tests for T01."""

from fastapi.testclient import TestClient

from backend.main import app, create_app


def test_unknown_route_returns_404_error_format() -> None:
    """Unknown route returns 404 in the doc 05 error contract format."""
    client = TestClient(app)
    response = client.get("/nonexistent-route")
    assert response.status_code == 404
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "NOT_FOUND"
    assert isinstance(body["error"]["message"], str)
    assert len(body["error"]["message"]) > 0


def test_validation_error_returns_422_error_format() -> None:
    """Request validation failures return 422 with code VALIDATION_ERROR."""
    test_app = create_app()

    @test_app.get("/_test-validate/{item_id}")
    async def _validate_route(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    client = TestClient(test_app)
    response = client.get("/_test-validate/not-an-int")
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(body["error"]["message"], str)


def test_unhandled_exception_returns_500_without_traceback() -> None:
    """Unhandled exceptions return 500 INTERNAL_ERROR without stack trace details."""
    test_app = create_app()

    @test_app.get("/_test-crash")
    async def _crash_route() -> None:
        raise RuntimeError("sensitive internal detail")

    client = TestClient(test_app, raise_server_exceptions=False)
    response = client.get("/_test-crash")
    assert response.status_code == 500
    body = response.json()
    assert body == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An internal error occurred.",
        }
    }
    assert "Traceback" not in response.text
    assert "sensitive internal detail" not in response.text
