import feedparser
def test():
    urls = [
        "https://www.fiercebiotech.com/rss/xml",
        "https://www.biospace.com/rss/news",
        "https://www.genengnews.com/feed/"
    ]
    for url in urls:
        f = feedparser.parse(url)
        print(url, "Found:", len(f.entries))
        if f.entries:
            print("  Title:", f.entries[0].title)
            print("  Link:", f.entries[0].link)
test()
