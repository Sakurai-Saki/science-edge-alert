import json, os, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

FEED = "https://www.ymsh.tp.edu.tw/?" + urllib.parse.urlencode({"s": "Science Edge", "feed": "rss2"})
SEEN = "seen.json"


def fetch():
    req = urllib.request.Request(FEED, headers={"User-Agent": "news-checker"})
    with urllib.request.urlopen(req, timeout=60) as r:
        root = ET.fromstring(r.read())
    return [{k: i.findtext(k) for k in ("guid", "title", "link")} for i in root.findall(".//item")]


def post(url, data, headers=None):
    req = urllib.request.Request(url, json.dumps(data).encode(), headers or {})
    urllib.request.urlopen(req, timeout=60).close()


def notify(title, link):
    # iPhone push through the ntfy app
    post("https://ntfy.sh/", {"topic": os.environ["NTFY_TOPIC"], "title": "Science Edge",
                              "message": title, "click": link})
    # GitHub issue, which GitHub also emails to you
    repo = os.environ["GITHUB_REPOSITORY"]
    owner = repo.split("/")[0]
    post(f"https://api.github.com/repos/{repo}/issues",
         {"title": title, "body": f"@{owner}\n\n{link}"},
         {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "news-checker"})


def main():
    if "--test" in sys.argv:
        notify("Test alert: your Science Edge checker works", "https://www.ymsh.tp.edu.tw/?s=Science+Edge")
        return
    items = fetch()
    if "--dry-run" in sys.argv:
        print(len(items), "posts found")
    seen = {}
    if os.path.exists(SEEN):
        with open(SEEN, encoding="utf-8") as f:
            seen = json.load(f)
    new = [i for i in reversed(items) if seen.get(i["guid"]) != i["title"]]
    print(len(new), "new or retitled")
    for i in new:
        print(i["title"])
        if "--dry-run" not in sys.argv:
            notify(i["title"], i["link"])
            seen[i["guid"]] = i["title"]
            with open(SEEN, "w", encoding="utf-8") as f:
                json.dump(seen, f, ensure_ascii=False, indent=2)


main()
