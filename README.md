# CSE 462 Final Project - Radio Shazam

## getting audio files

First run `uv run getUrl.py list.txt urls.txt`. This will get all the songs in list.txt (each line should be its own song name),
search the song on YouTube, then add it as a row in the urls.txt TSV file.

After that run `uv run download.py urls.txt` and it will download the songs to `./songs/<song name>`.

## building the database

Run `uv run db.py songs/` and it will create the database at `db.pickle.`

## running the app

Download shazam icon to this folder and call it `shazam.png`.

Plug in RTl-SDR. Run `uv run app.py`. Choose radio station. Press the big shazam button.
