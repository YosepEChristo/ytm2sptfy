from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from urllib.parse import urlparse, parse_qs
from ytmusicapi import YTMusic

app = FastAPI(title="ytm2sptfy - backend (dev)")

# allow your Next dev server origin (adjust if different)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PlaylistRequest(BaseModel):
    playlist: str  # playlist URL or playlist id


class TrackOut(BaseModel):
    title: str
    artists: List[str]
    videoId: Optional[str] = None
    duration: Optional[str] = None


def extract_playlist_id(s: str) -> str:
    s = s.strip()
    if s.startswith("http://") or s.startswith("https://"):
        try:
            parsed = urlparse(s)
            qs = parse_qs(parsed.query)
            if "list" in qs and qs["list"]:
                return qs["list"][0]
        except Exception:
            pass
    # fallback: assume it's already an id like "PLxxxx"
    if s:
        return s
    raise ValueError("Could not parse playlist id from input")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ytm/playlist")
def read_ytm_playlist(req: PlaylistRequest):
    try:
        playlist_id = extract_playlist_id(req.playlist)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Initialize YTMusic (public playlists usually work without auth)
    try:
        ytm = YTMusic()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to init YTMusic: {e}")

    try:
        data = ytm.get_playlist(playlist_id, limit=None)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching playlist: {e}")

    tracks_raw = data.get("tracks", [])
    tracks_out = []
    for t in tracks_raw:
        artists = []
        if t.get("artists"):
            artists = [a.get("name") for a in t.get("artists", []) if a.get("name")]
        tracks_out.append(TrackOut(
            title=t.get("title") or "",
            artists=artists,
            videoId=t.get("videoId"),
            duration=t.get("duration")
        ).dict())

    return {
        "playlist_id": playlist_id,
        "title": data.get("title"),
        "author": data.get("author"),
        "track_count": len(tracks_out),
        "tracks": tracks_out
    }
