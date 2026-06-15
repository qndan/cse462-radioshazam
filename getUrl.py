import time
import threading
import sys
from yt_dlp import YoutubeDL


def search(name: str):
    try:
        with YoutubeDL() as ydl:
            results = ydl.extract_info(
                f"ytsearch3:{name}",
                download=False
            )

            videos = [
                v
                for v in results["entries"]
                if v.get("view_count") is not None
            ]

            if not videos:
                videos = results["entries"]
            else:
                videos.sort(key=lambda v: v["view_count"], reverse=True)

            return videos[0]
    except Exception as e:
        print(f"\x1b[31mFailed to search {name}\x1b[0m: {e}")


def main(list: str, output: str):
    with open(list, mode="r") as f:
        with open(output, mode="w") as f2:
            contents = f.readlines()
            contents = map(lambda x: x.strip(), contents)
            contents = filter(lambda x: x and not x.startswith("#"), contents)

            for name in contents:
                info = search(name)
                if not info: continue

                f2.write(f"{name}\t{info["id"]}\t{info["webpage_url"]}\n")

                # break time
                time.sleep(5)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
