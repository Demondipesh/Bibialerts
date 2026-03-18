import requests
from bs4 import BeautifulSoup

html = requests.get("https://www.youtube.com/@BinanceYoutube").text
soup = BeautifulSoup(html, "html.parser")
tag = soup.find("link", {"rel": "alternate", "type": "application/rss+xml"})
if tag:
    print("RSS Feed:", tag.get("href"))
else:
    import re
    match = re.search(r'channelId":"([^"]+)"', html)
    if match:
        print("Channel ID from regex:", match.group(1))
    else:
        print("Not found completely.")
