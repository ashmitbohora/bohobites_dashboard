from pathlib import Path
import pandas as pd
import numpy as np

def build_videos_df(data_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(data_dir / "Scraped_Data.csv")

    cols_to_keep = [
        "id","createTime","desc",
        "stats.playCount","stats.diggCount","stats.commentCount","stats.shareCount",
        "stats.collectCount","statsV2.repostCount",
        "authorStats.followerCount","authorStats.videoCount",
        "music.title","music.original",
        "video.duration","video.ratio","video.definition",
        "imagePost.images","imagePost.title",
    ]

    rename = {
        "id": "video_id",
        "createTime": "unix_create_time",
        "desc": "caption",
        "stats.playCount": "views",
        "stats.diggCount": "likes",
        "stats.commentCount": "comments",
        "stats.shareCount": "shares",
        "stats.collectCount": "saves",
        "statsV2.repostCount": "reposts",
        "authorStats.followerCount": "followers_at_post",
        "authorStats.videoCount": "author_video_count",
        "music.title": "sound_title",
        "music.original": "sound_original",
        "video.duration": "duration_s",
        "video.ratio": "aspect_ratio",
        "video.definition": "definition",
        "imagePost.images": "image_images",
        "imagePost.title": "image_title",
    }

    df = df[cols_to_keep].rename(columns=rename)

    # time

    df["create_time"] = (
        pd.to_datetime(df["unix_create_time"], unit="s", utc=True)
        .dt.tz_convert("America/Chicago")
        .dt.tz_localize(None)
    )
    df["post_date"] = df["create_time"].dt.floor("D")
    df["weekday"] = df["create_time"].dt.day_name()
    df["hour"] = df["create_time"].dt.hour
    
    # numeric
    num_cols = ["views","likes","comments","shares","saves","reposts","followers_at_post","duration_s"]
    for c in num_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # flags
    df["is_photo_post"] = df.get("image_images", pd.Series([np.nan]*len(df))).notna()

    # dedupe
    df = df.sort_values("create_time").drop_duplicates("video_id", keep="last")

    # engagement
    df["engagement_rate_pct"] = (
        (df["likes"].fillna(0) + df["comments"].fillna(0) + df["shares"].fillna(0) + df["saves"].fillna(0))
        / df["views"].replace(0, np.nan)
    ) * 100

    df["engagement_rate_pct"] = (
        df["engagement_rate_pct"]
        .replace([np.inf, -np.inf], np.nan)
        .round(2)
    )

    return df