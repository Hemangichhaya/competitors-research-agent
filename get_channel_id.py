# import requests
# from dotenv import load_dotenv
# import os   

# load_dotenv()


# CHANNEL_NAME = "Microsoft365"  # Without @
# API_KEY = os.getenv("YOUTUBE_API_KEY")

# # Step 1: Search for the channel
# search_url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={CHANNEL_NAME}&type=channel&key={API_KEY}"
# response = requests.get(search_url).json()

# if "items" in response:
#     for item in response["items"]:
#         channel_id = item["snippet"]["channelId"]
#         channel_title = item["snippet"]["title"]
#         print(f"Channel: {channel_title} | ID: {channel_id}")
# else:
#     print("No channels found.")


import requests
from dotenv import load_dotenv
import os

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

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
            print(f"✅ Found channel: '{channel_title}' | ID: {channel_id}")
            return channel_id
        else:
            print(f"❌ No YouTube channel found for '{query}'.")
            return None

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return None
    except KeyError as e:
        print(f"❌ Unexpected response format: {e}")
        return None


# === Example Usage ===
if __name__ == "__main__":
    # Test with different formats
    names = ["@Microsoft365", "Microsoft365", "@Google", "NonExistentChannel123"]

    for name in names:
        cid = get_channel_id(name)
        if cid:
            print(f"Channel ID: {cid}\n")
        else:
            print("Failed to retrieve channel ID.\n")