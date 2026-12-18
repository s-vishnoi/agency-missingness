from fastapi.testclient import TestClient
from service.api import app

client = TestClient(app)


def test_snapshot():
    assert any(r["ori"] == "AK00101" for r in client.get("/api/agencies?q=anchorage").json())
    result = client.get("/api/missingness/ak00101/1980").json()
    assert (result["missing"], result["expected"]) == (81, 348)
    assert result["fraction"] == 81 / 348
    assert result["metadata"]["method"].endswith("Step 2b")
    assert len(result["metadata"]["sha256"]) == 64


def test_unavailable():
    result = client.get("/api/missingness/OH00501/1980").json()
    assert result["expected"] == 0 and result["fraction"] is None
    assert client.get("/api/missingness/AK00101/2020").status_code == 404
    assert client.get("/api/missingness/bad/1980").status_code == 422
    assert client.get("/api/missingness/AK00101/year").status_code == 422
    assert client.get("/api/agencies?q=a").status_code == 422


def test_december_adjustment():
    result = client.get("/api/missingness/AK00105/1995").json()
    assert (result["forgiven"], result["missing"], result["expected"]) == (209, 1, 19)
    assert result["fraction"] == 1 / 19
