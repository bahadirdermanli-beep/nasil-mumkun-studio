"""Collect available YouTube Analytics metrics and generate conservative recommendations."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path

def recommend(row):
    views=row.get("views")
    if views is None or views<100:
        return ["Insufficient views for reliable retention conclusions"]
    result=[]
    percentage=row.get("averageViewPercentage")
    if percentage is not None and percentage<35:
        result.append("Review opening hook, pacing and title-content alignment")
    if percentage is not None and percentage>=45:
        result.append("Consider related topics; validate across multiple episodes")
    return result or ["Continue collecting data"]

def collect(video_id, published, output):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    creds=Credentials.from_authorized_user_info(json.loads(os.environ["YOUTUBE_TOKEN_JSON"]))
    service=build("youtubeAnalytics","v2",credentials=creds,cache_discovery=False)
    start=dt.date.fromisoformat(published)
    today=dt.datetime.now(dt.timezone.utc).date()
    records=[]
    for days in (1,3,7):
        end=start+dt.timedelta(days=days-1)
        if end>=today:
            continue
        record={"window_calendar_days":days,"start":str(start),"end":str(end)}
        try:
            data=service.reports().query(ids="channel==MINE",startDate=str(start),endDate=str(end),metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",filters="video=="+video_id).execute()
            rows=data.get("rows",[])
            metrics=dict(zip([c["name"] for c in data["columnHeaders"]],rows[0])) if rows else {}
            record["metrics"]=metrics
            record["recommendations"]=recommend(metrics)
        except HttpError as exc:
            record["error"]=f"Analytics unavailable: HTTP {exc.resp.status}"
        record["unavailable_metrics"]=["impressions","ctr","retention_30s","shorts_viewed_ratio"]
        records.append(record)
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({"video_id":video_id,"windows":records,"note":"Calendar-day windows; reporting delays may affect results. No automatic metadata changes."},indent=2),encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("video_id")
    p.add_argument("published")
    p.add_argument("output")
    a=p.parse_args()
    collect(a.video_id,a.published,a.output)
