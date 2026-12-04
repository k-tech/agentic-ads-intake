def test_public_analytics_configuration_is_opt_in_and_excludes_admin(client, monkeypatch):
    from app.config import config

    monkeypatch.setattr(config(), "gtm_container_id", "")
    page = client.get("/").text
    assert 'data-gtm-container-id=""' in page
    monkeypatch.setattr(config(), "gtm_container_id", "GTM-TVFLK72R")
    page = client.get("/post/sample-slug").text
    assert 'data-gtm-container-id="GTM-TVFLK72R"' in page
    assert 'data-public-origin="http://localhost:8001"' in page
    assert 'aa-analytics' not in client.get("/admin").text
