from app.blog_render import reference_labels


def test_original_reference_titles_and_localized_source_names():
    adcp = {"title": "Release Notes", "title_en": "Alternate label", "source_name": "AdCP 官方版本记录",
            "url": "https://raw.githubusercontent.com/adcontextprotocol/adcp/main/docs/reference/release-notes.mdx"}
    assert reference_labels(adcp, "en") == ("AdCP Official Release Notes", "Release Notes")
    assert reference_labels(adcp, "zh") == ("AdCP 官方版本记录", "Release Notes")

    signal = {"title": "新版说明", "source_name": "研究资料目录", "url": "https://www.example.org/news"}
    assert reference_labels(signal, "en") == ("example.org", "example.org")
    assert reference_labels(signal, "zh") == ("研究资料目录", "新版说明")
    assert reference_labels({**signal, "source_name": "IAB Tech Lab", "title_en": "New guide"}, "en") == (
        "IAB Tech Lab", "New guide",
    )
