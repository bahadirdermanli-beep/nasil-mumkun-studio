import json
import os
import re
from pathlib import Path
import sys
import time

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

CHANNEL = "UChAIL8nxiUg3VlXapF8m4CQ"
SPONSOR = ("🎬 Video Sponsoru: Kartvizit Marketim\n"
           "Profesyonel kartvizit tasarımları ve premium baskı çözümleri için: "
           "https://www.kartvizitmarketim.com/")
root = Path(sys.argv[1])
metadata = Path(__file__).with_name("youtube.md").read_text()
yt = build("youtube", "v3", credentials=Credentials.from_authorized_user_info(
    json.loads(os.environ["YOUTUBE_TOKEN_JSON"])), cache_discovery=False)
channels = yt.channels().list(mine=True, part="id,contentDetails").execute()["items"]
if len(channels) != 1 or channels[0]["id"] != CHANNEL:
    raise RuntimeError("Unexpected YouTube channel")
playlist = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]

uploads = {}
page = yt.playlistItems().list(playlistId=playlist, part="snippet", maxResults=50)
while page:
    result = page.execute(num_retries=4)
    for item in result["items"]:
        snippet = item["snippet"]
        uploads.setdefault(snippet["title"], []).append(snippet["resourceId"]["videoId"])
    page = yt.playlistItems().list_next(page, result)

def details(video_id):
    return yt.videos().list(id=video_id, part="snippet,status,contentDetails,paidProductPlacementDetails").execute(num_retries=4)["items"][0]

def duration_seconds(value):
    match = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", value)
    if not match:
        raise ValueError(f"Invalid duration: {value}")
    hours, minutes, seconds = (int(group or 0) for group in match.groups())
    return hours * 3600 + minutes * 60 + seconds

def verify(video, expected_description, duration):
    assert video["snippet"]["channelId"] == CHANNEL
    assert video["snippet"]["description"] == expected_description
    reported = video["contentDetails"]["duration"]
    assert abs(duration_seconds(reported) - duration_seconds(duration)) <= 1, reported
    assert video["paidProductPlacementDetails"]["hasPaidProductPlacement"] is True
    assert video["status"].get("containsSyntheticMedia") is not False

pending = []
for kind, block, cover, duration in zip(
    ("documentary", "shorts"), metadata.split("\n# Shorts\n"),
    ("belgesel-kapak.jpg", "shorts-kapak.jpg"), ("PT9M56S", "PT46S"), strict=True
):
    header, description = block.split("## Açıklama\n", 1)
    description = description.strip()
    title = next(line.removeprefix("Başlık — ") for line in header.splitlines() if line.startswith("Başlık — "))
    tags = next(line.removeprefix("Etiketler — ").split(", ") for line in header.splitlines() if line.startswith("Etiketler — "))
    assert description.endswith(SPONSOR) and len(description) <= 5000
    assert len(uploads.get(title, [])) <= 1, "Duplicate titles in uploads"
    existing = uploads.get(title)
    if existing:
        video_id = existing[0]
        print(kind, "existing", video_id, flush=True)
    else:
        request = yt.videos().insert(
            part="snippet,status,paidProductPlacementDetails",
            body={
                "snippet": {"title": title, "description": description, "tags": tags,
                            "categoryId": "28", "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
                "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                           "containsSyntheticMedia": True},
                "paidProductPlacementDetails": {"hasPaidProductPlacement": True},
            },
            media_body=MediaFileUpload(str(root / f"{kind}.mp4"), mimetype="video/mp4",
                                       resumable=True, chunksize=8 * 1024 * 1024),
        )
        response = None
        while response is None:
            progress, response = request.next_chunk(num_retries=5)
            if progress:
                print(kind, "upload", round(progress.progress() * 100), flush=True)
        video_id = response["id"]
        print(kind, "uploaded", video_id, flush=True)
    try:
        thumbnail = yt.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(root / cover), mimetype="image/jpeg"),
        ).execute(num_retries=4)
        print(kind, "thumbnail", bool(thumbnail.get("items")), flush=True)
    except HttpError as error:
        print(kind, "thumbnail API status", error.resp.status, flush=True)
    pending.append((kind, video_id, description, duration))

for _ in range(90):
    statuses = [details(video_id)["status"]["uploadStatus"] for _, video_id, _, _ in pending]
    if any(status in {"failed", "rejected", "deleted"} for status in statuses):
        raise RuntimeError(f"Video processing failed: {statuses}")
    if all(status == "processed" for status in statuses):
        break
    time.sleep(10)
else:
    raise RuntimeError("Video processing still pending")

for kind, video_id, description, duration in pending:
    verify(details(video_id), description, duration)

for kind, video_id, description, duration in pending:
    if details(video_id)["status"]["privacyStatus"] != "public":
        yt.videos().update(part="status", body={"id": video_id, "status": {
            "privacyStatus": "public", "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        }}).execute(num_retries=4)
    final = details(video_id)
    verify(final, description, duration)
    assert final["status"]["privacyStatus"] == "public"
    print("VERIFIED_PUBLIC", kind, video_id, final["contentDetails"]["duration"],
          "paid=true", "synthetic=" + str(final["status"].get("containsSyntheticMedia", "not returned")),
          flush=True)
