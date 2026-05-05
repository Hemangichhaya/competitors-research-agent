import os
import requests
from dotenv import load_dotenv

load_dotenv()

# Set your YouTube API key as an environment variable
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")  # Or replace with your key directly

def get_channel_id(channel_name_or_handle):
    """
    Fetch the YouTube Channel ID from a channel name or @handle.
    
    Args:
        channel_name_or_handle (str): Channel name or @handle (e.g., 'Microsoft365' or '@Microsoft365')
    
    Returns:
        str: Channel ID if found, else None
    """
    if not YOUTUBE_API_KEY:
        raise ValueError("YOUTUBE_API_KEY not found in environment variables.")

    # Remove '@' if present
    query = channel_name_or_handle.lstrip('@').strip()

    if not query:
        print("Invalid channel name provided.")
        return None

    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "channel",
        "key": YOUTUBE_API_KEY,
        "maxResults": 1  # We want the most relevant match
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()

        if "items" in data and len(data["items"]) > 0:
            channel_id = data["items"][0]["snippet"]["channelId"]
            channel_title = data["items"][0]["snippet"]["title"]
            print(f" Found channel: '{channel_title}' | ID: {channel_id}")
            return channel_id
        else:
            print(f" No YouTube channel found for '{query}'.")
            return None

    except requests.exceptions.RequestException as e:
        print(f" Request failed: {e}")
        return None
    except KeyError as e:
        print(f" Unexpected response format: {e}")
        return None

def fetch_latest_videos(name: str):

    channel_id = get_channel_id(name)
    base = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "channelId": channel_id,
        "maxResults": 10,
        "order": "date",
        "type": "video",
        "key": YOUTUBE_API_KEY
    }

    res = requests.get(base, params=params)
    items = res.json().get("items", [])

    videos = []
    for vid in items:
        title = vid["snippet"]["title"]
        desc = vid["snippet"]["description"]
        video_id = vid["id"]["videoId"]
        url = f"https://www.youtube.com/watch?v={video_id}"

        videos.append({
            "title": title,
            "text": desc,
            "link": url,
        })

    return videos

# Example Usage
# if __name__ == "__main__":
#     # Replace with your target channel ID
#     channel_id = get_channel_id()  # Google Developers channel
    
#     videos = fetch_latest_videos(channel_id)
    
#     for video in videos:
#         print(f"Title: {video['title']}")
#         print(f"Description: {video['text']}")
#         print(f"Link: {video['link']}")
#         print("-" * 50)