"""Regression checks for real publisher layouts and their trust boundary."""
import pytest
from app.fetch import Fetched
from app.sources import article_links, html_entries


def document(url, html):
    return Fetched(url,html.encode(),'text/html')


@pytest.mark.parametrize('host,path',[
 ('www.yahooinc.com','/press/new-advertising-agent'),
 ('www.magnite.com','/press/agentic-advertising/'),
 ('pubmatic.com','/news/agent-release/'),
 ('openai.com','/index/new-agent/'),
 ('ads.tiktok.com','/business/en/blog/agent-release'),
])
def test_publisher_cards_do_not_enqueue_navigation_or_external_links(host,path):
    d=document('https://'+host+'/',f'<div><a href="{path}"><h6>Agent release</h6></a><a href="{path}">Read more</a><a href="/contact">Contact</a><a href="https://elsewhere.example{path}">Unapproved</a><a href="javascript:alert(1)">Unsafe</a></div>')
    assert article_links(d)==[('https://'+host+path,'Agent release',None)]


async def test_viant_follows_only_advertised_same_host_filter():
    d=document('https://www.viantinc.com/company/news/press-releases/', '<form data-js-form="press_release_filter"><input name="action" value="filter_press_release"></form><script>var ajaxUrl_press_release="https://www.viantinc.com/wp-admin/admin-ajax.php";</script>')
    calls=[]
    async def fetch(url):
        calls.append(url)
        return document(url,'<a href="/company/news/press-releases/new-agent/">New agent</a>')
    entries=await html_entries(d,fetch)
    assert entries[0][0]=='https://www.viantinc.com/company/news/press-releases/new-agent/'
    assert len(calls)==1 and 'action=filter_press_release' in calls[0]
    d.body=d.body.replace(b'https://www.viantinc.com/wp-admin', b'https://internal.example/wp-admin')
    with pytest.raises(ValueError):await html_entries(d,fetch)
    assert len(calls)==1


async def test_amazon_uses_advertised_newsroom_and_deduplicates_tracking():
    d=document('https://advertising.amazon.com/','<a href="/library/newsroom?ref_=nav">News</a>')
    async def fetch(url):
        assert url=='https://advertising.amazon.com/library/newsroom'
        return document(url,'<a href="/library/news/new-agent?ref_=one">New agent</a><a href="/library/news/new-agent?ref_=two">New agent</a><a href="/products">Products</a>')
    assert await html_entries(d,fetch)==[('https://advertising.amazon.com/library/news/new-agent','New agent',None)]


@pytest.mark.parametrize('host,wrapper', [('pubmatic.com','news-single'),('ads.tiktok.com','article-detail-page')])
def test_publisher_article_body_excludes_navigation(host,wrapper):
    from app.fetch import article_text
    body='Verified article facts about a CTV advertising agent. '*10
    d=document('https://'+host+'/news/story',f'<title>Article title</title><body><div>MENU AND PROMOTIONS</div><div class="{wrapper}"><h1>Article title</h1><p>{body}</p></div></body>')
    title,text,_,_=article_text(d)
    assert body.strip() in text
    assert 'MENU AND PROMOTIONS' not in text
