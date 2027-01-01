"""POST: बनी हुई photo और caption Facebook Page पर डालना।"""
import os

FB_API_VERSION = os.getenv("FB_API_VERSION") or "v25.0"


class Uncertain(RuntimeError):
    """request चली गई पर जवाब साफ़ नहीं: post हो भी सकती है।"""


def post_photo(image_path, caption):
    import requests
    url = f"https://graph.facebook.com/{FB_API_VERSION}/{os.environ['FB_PAGE_ID']}/photos"
    try:
        with open(image_path, "rb") as f:
            r = requests.post(url, files={"source": f}, timeout=120,
                              data={"caption": caption, "access_token": os.environ["FB_PAGE_TOKEN"]})
    except requests.RequestException as e:
        raise Uncertain(type(e).__name__) from None  # token log में न जाए
    if r.status_code >= 500:
        raise Uncertain(f"HTTP {r.status_code}")
    data = r.json()
    if "error" in data:
        err = data["error"]
        raise RuntimeError(f"Facebook error {err.get('code')}: {err.get('message')}")
    return data.get("post_id") or data.get("id")
