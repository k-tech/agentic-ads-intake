from bs4 import BeautifulSoup

from app.config import config


def test_landing_serves_both_editions_and_public_destinations(client):
    path = "/go/agentic-advertising/"
    for query, lang, title in (("", "en", "Agentic Ads Insights"), ("?lang=zh&utm_source=qa", "zh", "智能体广告洞察")):
        response = client.get(path + query)
        assert response.status_code == 200
        doc = BeautifulSoup(response.text, "html.parser")
        assert doc.html["lang"] == lang and doc.select_one("#page h1").get_text() == title
        assert doc.select_one('link[rel="canonical"]')["href"] == config().public_url.rstrip("/") + path + "?lang=" + lang
        assert doc.select_one("#page .action")["href"] == "/?lang=" + lang
        assert len(doc.select("#page .story-link")) == 3
        cards = doc.select("#page .pile > article")
        assert [(card["data-panel"], card["data-depth"]) for card in cards] == [
            ("0", "0"), ("1", "1"), ("2", "2")
        ]
        assert ["inert" in card.attrs for card in cards] == [False, True, True]
        assert [button["data-lens"] for button in doc.select("#page .pile + .tabs button")] == ["0", "1", "2"]
        assert all(a["href"].endswith("?lang=" + lang) for a in doc.select("#page .story-link"))
        assert client.get(doc.select_one("script[type=module]")["src"]).status_code == 200
