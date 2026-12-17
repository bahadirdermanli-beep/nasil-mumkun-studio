"""Schedule an approved, QC-passed video privately, then verify YouTube publishAt."""
import datetime as dt
import json
import os
import pathlib
import time
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from upload_youtube import upload_thumbnail

CHANNEL="UChAIL8nxiUg3VlXapF8m4CQ"
CAPTION_NAME="Türkçe"
UTC=dt.timezone.utc

def parse_time(value):
    t=dt.datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None:
        raise ValueError("Publish time must include timezone")
    return t.astimezone(UTC)

def require_future(t):
    if t<=dt.datetime.now(UTC)+dt.timedelta(minutes=2):
        raise RuntimeError("Scheduled time is too close or in the past; never publish immediately")

def video_info(youtube,video_id):
    result=youtube.videos().list(part="snippet,status,paidProductPlacementDetails",id=video_id).execute(num_retries=3)
    items=result.get("items",[])
    if len(items)!=1 or items[0]["snippet"]["channelId"]!=CHANNEL:
        raise RuntimeError("Cannot verify the upload on the expected channel")
    return items[0]

def find_existing(youtube,playlist,title):
    found=[]
    token=None
    while True:
        page=youtube.playlistItems().list(part="snippet",playlistId=playlist,maxResults=50,pageToken=token).execute(num_retries=3)
        found += [i["snippet"]["resourceId"]["videoId"] for i in page.get("items",[]) if i["snippet"]["title"]==title]
        token=page.get("nextPageToken")
        if not token:break
    if len(found)>1:raise RuntimeError("More than one video has approved title; no duplicate upload")
    return found[0] if found else None

def wait_processed(youtube,video_id):
    for _ in range(60):
        v=video_info(youtube,video_id)
        state=v["status"].get("uploadStatus")
        if state=="processed":return v
        if state not in ("uploaded",):raise RuntimeError("Upload processing status: "+str(state))
        time.sleep(15)
    raise RuntimeError("Video still processing; remains private")

def ensure_captions(youtube,video_id,root):
    srt=root/"captions.srt"
    if not srt.is_file() or not srt.stat().st_size:raise RuntimeError("Required Turkish captions missing")
    def entries():
        return youtube.captions().list(part="snippet",videoId=video_id).execute(num_retries=3).get("items",[])
    tracks=[i for i in entries() if i["snippet"].get("language")=="tr" and i["snippet"].get("name")==CAPTION_NAME]
    if len(tracks)>1:raise RuntimeError("Duplicate caption tracks; review")
    if not tracks:
        youtube.captions().insert(part="snippet",body={"snippet":{"videoId":video_id,"language":"tr","name":CAPTION_NAME,"isDraft":False}},media_body=MediaFileUpload(str(srt),mimetype="application/octet-stream")).execute(num_retries=3)
    for _ in range(24):
        tracks=[i for i in entries() if i["snippet"].get("language")=="tr" and i["snippet"].get("name")==CAPTION_NAME]
        if len(tracks)==1:
            status=tracks[0]["snippet"].get("status")
            if status=="serving" and tracks[0]["snippet"].get("isDraft") is False:
                print("Turkish captions confirmed:",tracks[0]["id"],flush=True)
                return
            if status=="failed":raise RuntimeError("Caption processing failed")
        time.sleep(5)
    raise RuntimeError("Captions not verified; video remains private")

def main():
    at=parse_time(os.environ["YOUTUBE_PUBLISH_AT"])
    require_future(at)
    publish_at=at.isoformat().replace("+00:00","Z")
    creds=Credentials.from_authorized_user_info(json.loads(os.environ["YOUTUBE_TOKEN_JSON"]))
    yt=build("youtube","v3",credentials=creds,cache_discovery=False)
    channels=yt.channels().list(part="id,contentDetails",mine=True).execute(num_retries=3).get("items",[])
    if len(channels)!=1 or channels[0]["id"]!=CHANNEL:raise RuntimeError("Wrong or ambiguous YouTube channel")
    root=pathlib.Path(os.environ["VIDEO_ROOT"])
    video=root/"video.mp4"
    description=(root/"description.txt").read_text(encoding="utf-8").strip()
    title=os.environ["VIDEO_TITLE"]
    if not video.is_file() or video.stat().st_size==0:raise RuntimeError("Missing video")
    if len(description)>5000 or not description.endswith("https://www.kartvizitmarketim.com/"):raise RuntimeError("Invalid description or sponsor footer")
    if not (root/"captions.srt").is_file():raise RuntimeError("Missing captions before upload")
    if os.environ.get("REQUIRE_THUMBNAIL")=="true" and not (root/"thumbnail.jpg").is_file():raise RuntimeError("Required cover missing")
    playlist=channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    video_id=find_existing(yt,playlist,title)
    if video_id:
        info=video_info(yt,video_id)
        status=info["status"]
        if status.get("privacyStatus")!="private":raise RuntimeError("Existing video is not private; not reuploading or changing it")
        if info["snippet"].get("description","").strip()!=description:raise RuntimeError("Existing title has different metadata; not changing it")
        print("Reusing exact private upload:",video_id,flush=True)
        if status.get("publishAt"):
            if parse_time(status["publishAt"])!=at:raise RuntimeError("Existing schedule differs; not changing it")
            print("Already scheduled:",video_id,publish_at,flush=True)
            return
    else:
        req=yt.videos().insert(part="snippet,status,paidProductPlacementDetails",body={
            "snippet":{"title":title,"description":description,"categoryId":"28","defaultLanguage":"tr","tags":[os.environ["VIDEO_TOPIC"],"Keşif Mekaniği","mühendislik","belgesel"]},
            "status":{"privacyStatus":"private","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True},
            "paidProductPlacementDetails":{"hasPaidProductPlacement":True}},
            media_body=MediaFileUpload(str(video),chunksize=8*1024*1024,resumable=True,mimetype="video/mp4"))
        result=None
        while result is None:
            progress,result=req.next_chunk(num_retries=5)
            if progress:print("Private upload:",round(progress.progress()*100),"%",flush=True)
        video_id=result["id"]
        print("Private video created:",video_id,flush=True)
    info=wait_processed(yt,video_id)
    if info["status"].get("privacyStatus")!="private":raise RuntimeError("Expected private upload")
    if info.get("paidProductPlacementDetails",{}).get("hasPaidProductPlacement") is not True:
        raise RuntimeError("Paid promotion disclosure was not confirmed; video remains private")
    upload_thumbnail(yt,root,video_id)
    ensure_captions(yt,video_id,root)
    require_future(at)
    status={k:info["status"][k] for k in ("license","embeddable","publicStatsViewable","selfDeclaredMadeForKids","containsSyntheticMedia") if k in info["status"]}
    status.update({"privacyStatus":"private","publishAt":publish_at})
    yt.videos().update(part="status",body={"id":video_id,"status":status}).execute(num_retries=3)
    verified=video_info(yt,video_id)
    s=verified["status"]
    if s.get("privacyStatus")!="private" or not s.get("publishAt") or parse_time(s["publishAt"])!=at:
        raise RuntimeError("YouTube did not verify requested publication time")
    report={"video_id":video_id,"title":title,"privacy":s["privacyStatus"],"publish_at":s["publishAt"],"url":"https://www.youtube.com/watch?v="+video_id,"captions_verified":True}
    (root/"schedule.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SCHEDULE_VERIFIED "+json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
