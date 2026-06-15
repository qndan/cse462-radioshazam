import sys
import csv
from yt_dlp import YoutubeDL


ytdl_opts = {
    "outtmpl": "./songs/%(title)s.%(ext)s",
    "overwrites": True,
    "postprocessors": [{
        "key": "FFmpegExtractAudio",
        "preferredcodec": "mp3",
        "preferredquality": 192
    }]
}


def main(list_path: str):
    with open(list_path, mode="r") as f:
        reader = csv.reader(f, delimiter="\t")

        urls = []
        for row in reader:
            print(row)
            urls.append(row[1])

        with YoutubeDL(ytdl_opts) as ydl:
            ydl.download(urls)


if __name__ == "__main__":
    main(sys.argv[1])
