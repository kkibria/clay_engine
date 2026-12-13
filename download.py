import json
import pathlib
import urllib.request

repo = "https://api.github.com/repos/blender/blender/contents"
ref = "d72ddb81ae"
root = "source/blender/draw/engines/clay"
destination = pathlib.Path("clay")

def download(path):
    url = f"{repo}/{path}?ref={ref}"
    req = urllib.request.Request(
        url, headers={"User-Agent": "clay-downloader"}
    )
    with urllib.request.urlopen(req) as response:
        entries = json.load(response)

    for entry in entries:
        target = destination / pathlib.Path(entry["path"]).relative_to(root)
        if entry["type"] == "dir":
            download(entry["path"])
        elif entry["type"] == "file":
            target.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(entry["download_url"], target)
            print(target)

download(root)