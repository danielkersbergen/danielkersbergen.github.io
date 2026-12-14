"""Upload the newest finished Short to YouTube with the Data API (used by the cloud run).
  python tools/upload_youtube.py [output/<session>-<TICKER>]
Needs env YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (from tools/get_youtube_token.py, run once on the laptop).
YT_PRIVACY: private (default; an API project YouTube has not audited can only upload private) | public | unlisted.
Writes <out>/youtube.json with the video id; a folder that already has one is skipped (no double uploads)."""
import glob
import json
import os
import sys

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def newest():
    done = [d for d in glob.glob(os.path.join(ROOT, "output", "*")) if glob.glob(os.path.join(d, "*.mp4")) and os.path.exists(os.path.join(d, "upload.json"))]
    return max(done, key=os.path.getmtime) if done else None


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else newest()
    if not out:
        sys.exit("no finished video to upload")
    if os.path.exists(os.path.join(out, "youtube.json")):
        print("already uploaded:", out)
        return
    mp4 = [m for m in glob.glob(os.path.join(out, "*.mp4"))][0]
    meta = json.load(open(os.path.join(out, "upload.json"), encoding="utf-8"))
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {"snippet": {"title": meta["title"][:100], "description": meta["description"][:4900], "tags": meta["tags"],
                        "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "private"), "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(mp4, chunksize=-1, resumable=True))
    res = None
    while res is None:
        _, res = req.next_chunk()
    json.dump({"id": res["id"], "privacy": res["status"]["privacyStatus"]}, open(os.path.join(out, "youtube.json"), "w"))
    print(f"uploaded https://youtu.be/{res['id']} ({res['status']['privacyStatus']})")


if __name__ == "__main__":
    main()
