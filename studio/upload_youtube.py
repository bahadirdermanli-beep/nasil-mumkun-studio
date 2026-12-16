import os, json, pathlib
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

def upload_thumbnail(youtube, root, video_id):
    cover = root / "thumbnail.jpg"
    if not cover.is_file():
        if os.environ.get("REQUIRE_THUMBNAIL") == "true":
            raise RuntimeError("Required thumbnail missing")
        return
    if not 0 < cover.stat().st_size < 2 * 1024 * 1024:
        raise RuntimeError("Thumbnail must be below 2 MiB")
    response = youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(cover), mimetype="image/jpeg")).execute(num_retries=3)
    if not response.get("items"):
        raise RuntimeError("Thumbnail upload not confirmed")
    print("Thumbnail confirmed for:", video_id)

def main():
    creds=Credentials.from_authorized_user_info(json.loads(os.environ["YOUTUBE_TOKEN_JSON"]))
    youtube=build("youtube","v3",credentials=creds,cache_discovery=False)
    channels=youtube.channels().list(part="id",mine=True).execute().get("items",[])
    if len(channels)!=1 or channels[0]["id"]!="UChAIL8nxiUg3VlXapF8m4CQ":
        raise RuntimeError("Wrong or ambiguous YouTube channel; upload stopped")
    root=pathlib.Path(os.environ["VIDEO_ROOT"])
    video=root/os.environ.get("VIDEO_FILE","marmaray.mp4")
    description=(root/"description.txt").read_text(encoding="utf-8")
    if not video.is_file() or video.stat().st_size==0: raise RuntimeError("Missing video")
    # Prevent accidental duplicates, including private uploads.
    channel=youtube.channels().list(part="contentDetails",mine=True).execute()["items"][0]
    playlist=channel["contentDetails"]["relatedPlaylists"]["uploads"]
    title=os.environ.get("VIDEO_TITLE","Marmaray Tüneline Neden Su Girmiyor? | Keşif Mekaniği")
    sponsored=os.environ.get("PAID_PROMOTION")=="true"
    if sponsored and not description.strip().endswith("https://www.kartvizitmarketim.com/"): raise RuntimeError("Missing sponsor footer")
    if os.environ.get("AUTO_THUMBNAIL") == "true" and not (root/"thumbnail.jpg").exists():
        from thumbnail_v11 import generate
        generate(video, root, os.environ["THUMBNAIL_TEXT"])
    if os.environ.get("REQUIRE_THUMBNAIL") == "true" and not (root/"thumbnail.jpg").is_file():
        raise RuntimeError("Required thumbnail missing before video upload")
    token=None
    while True:
        page=youtube.playlistItems().list(part="snippet",playlistId=playlist,maxResults=50,pageToken=token).execute()
        for item in page.get("items",[]):
            if item["snippet"]["title"]==title:
                print("Existing upload: https://www.youtube.com/watch?v="+item["snippet"]["resourceId"]["videoId"])
                upload_thumbnail(youtube, root, item["snippet"]["resourceId"]["videoId"])
                return
        token=page.get("nextPageToken")
        if not token: break
    request=youtube.videos().insert(part="snippet,status,paidProductPlacementDetails",body={"snippet":{"title":title,"description":description[:5000],"categoryId":"28","defaultLanguage":"tr","tags":[os.environ.get("VIDEO_TOPIC","Marmaray"),"Keşif Mekaniği","mühendislik","belgesel"]},"paidProductPlacementDetails":{"hasPaidProductPlacement":sponsored},"status":{"privacyStatus":os.environ["YOUTUBE_PRIVACY"],"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}},media_body=MediaFileUpload(str(video),chunksize=8*1024*1024,resumable=True,mimetype="video/mp4"))
    result=None
    while result is None:
        progress,result=request.next_chunk(num_retries=5)
        if progress: print("Upload:",round(progress.progress()*100),"%")
    print("Uploaded: https://www.youtube.com/watch?v="+result["id"])
    print("Returned privacy:",result.get("status",{}).get("privacyStatus","unknown"))
    upload_thumbnail(youtube, root, result["id"])
if __name__=="__main__": main()
