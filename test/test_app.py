from app import app

def test_health():
    r = app.test_client().get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"

def test_load_burns_cpu():
    r = app.test_client().get("/load?ms=50")
    data = r.get_json()
    assert r.status_code == 200
    assert data["ms"] == 50 
    assert data["iterations"] > 0

def test_load_caps_and_validate():
    c = app.test_client()
    assert c.get("/load?ms=abc").status_code == 400
    assert c.get("load?ms=99999999999&x=1").get_json()["ms"] == 2000

def test_metrics_expose_counters():
    c = app.test_client()
    c.get("/health")
    body = c.get("/metrics").get_data(as_text=True)
    assert 'http_requests_total{endpoint="/health",method="GET",status="200"}' in body 
    assert "http_request_duration_seconds_bucket" in body 
    assert "http_requests_in_flight" in body 
