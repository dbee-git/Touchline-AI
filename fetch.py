import json, subprocess, concurrent.futures as cf
from pathlib import Path


def get(p):
    f = Path("/tmp/" + p.replace("/", "_"))
    if not f.exists():
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "60",
                "--retry",
                "2",
                "https://raw.githubusercontent.com/statsbomb/open-data/master/data/"
                + p
                + ".json",
                "-o",
                str(f) + ".part",
            ],
            check=True,
        )
        Path(str(f) + ".part").rename(f)
    return f


if __name__ == "__main__":
    matches = [
        i
        for p in ["43/106", "55/282", "11/27"]
        for i in json.load(get("matches/" + p).open())
    ]
    with cf.ThreadPoolExecutor(10) as pool:
        list(pool.map(get, ["events/" + str(i["match_id"]) for i in matches]))
