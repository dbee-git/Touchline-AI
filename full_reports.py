"""Live UEFA report retrieval audit. No articles are redistributed."""
from html.parser import HTMLParser
from urllib.request import Request, urlopen
import re
import retrieval

# Independent quiz prompts from Football365, TriviaGong and Hajma (README).
REPORTS = [
    ("uefachampionsleague/news/0252-0e99c19b0df2-c2e63df5c79b-1000--liverpool-beat-tottenham-to-win-sixth-european-cup/", "2019 Champions League final", "Salah"),
    ("news/0260-1033c96091a1-3d127374ef80-1000--report-highlights-bayern-triumph/", "2020 Champions League final", "Coman"),
    ("uefachampionsleague/news/0269-12650cedca55-37515f69768e-1000/", "2021 Champions League final", "Havertz"),
    ("uefachampionsleague/news/0282-1839b24603ef-36e94e63621d-1000--highlights-report-man-city-win-champions-league/", "2023 Champions League final", "Rodri"),
    ("uefaeuro/history/news/028f-1b5e5c2b7b67-d5faab9be20b-1000--euro-2024-final-spain-2-1-england-late-oyarzabal-winner-earns-la-roja-reco/", "2024 Euro final", "Oyarzabal"),
]
CASES = [(i, "Who scored the winner in the " + label + "?", player)
         for i, (_, label, player) in enumerate(REPORTS[:3])] + [
    (3, "Who scored the only goal in the 2023 Champions League final?", "Rodri"),
    (3, "Who did Manchester City defeat in the 2023 Champions League final?", "Inter"),
    (4, "Who scored Spain's winner against England in the 2024 final?", "Oyarzabal"),
]


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.current is not None:
            self.parts.append(" ".join("".join(self.current).split()))
            self.current = None


def run():
    docs, ids, available = [], [], set()
    for i, (path, label, anchor) in enumerate(REPORTS):
        year = label[:4]
        article = ("UEFA_Euro_2024_final" if "Euro" in label else
                   year + "_UEFA_Champions_League_final")
        for url in ["https://www.uefa.com/" + path,
                    "https://en.wikipedia.org/wiki/" + article]:
            parser = Paragraphs()
            try:
                req = Request(url, headers={"User-Agent":
                    "TouchlineResearch/1.0 (https://github.com/dbee-git/Touchline-AI)"})
                with urlopen(req, timeout=10) as response:
                    parser.feed(response.read().decode("utf8"))
            except (OSError, UnicodeError) as error:
                print(label, type(error).__name__, getattr(error, "code", ""))
                continue
            body = " ".join(dict.fromkeys(parser.parts))
            words = body.split()
            if len(words) >= 200 and anchor in body:
                print("Loaded", url, len(words), "words")
                break
        else:
            print(label, "insufficient article text")
            continue
        available.add(i)
        for start in range(0, len(words), 90):
            docs.append(label + ". " + " ".join(words[start:start+110]))
            ids.append(i)
    print("Report coverage", len(available), "/", len(REPORTS), "chunks", len(docs))
    if len(available) < 2:
        return
    for dense in ([False, True] if retrieval.enabled else [False]):
        hits = total = 0
        for i, query, answer in CASES:
            if i not in available:
                continue
            total += 1
            ranked = retrieval.retrieve(query, docs, dense=dense)
            hits += any(ids[j] == i and re.search(r"\b"+answer+r"\b", docs[j], re.I)
                        for j, *_ in ranked)
        print("Hybrid" if dense else "Lexical", "answer mention @3", hits, "/", total)


if __name__ == "__main__":
    run()
