import sys
import glob
import pickle

from .fingerprint import fingerprint_file
from .datamodel import FingerprintInfo


DB_FILE = "db.pickle"


db = {}


def build_db(songs_path: str):
    global db

    for file in glob.glob(f"{songs_path}/*.mp3"):
        fingerprints = fingerprint_file(file)
        for (hash, info) in fingerprints:
            if hash in db:
                db[hash].append(info)
            else:
                db[hash] = [info]

    with open(DB_FILE, mode="wb") as f:
        pickle.dump(db, f)


def search(hash) -> list[FingerprintInfo] | None:
    return db.get(hash)


if __name__ == "__main__":
    build_db(sys.argv[1])
else:
    with open(DB_FILE, mode="rb") as f:
        db = pickle.load(f)
