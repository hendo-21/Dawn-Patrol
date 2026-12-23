"""
This module supports firing a push notification via Pushcut providing users
with a helpful notification about surfer count and water quality.
"""

import base64

import cv2 as cv
import requests

from config import SURFLINE_SPOT_URL, GOING_SHORTCUT

IMAGE_WIDTH = 640


def send_notification(surfer_count, water_status, image_path, api_key, endpoint_url):
    if water_status == "Closed":
        msg = "🚫 Water's closed today - contaminated. Stay out."
    elif surfer_count is None:
        msg = "Could not get surfer count this morning. Check stream for issues."
    elif surfer_count <= 5:
        msg = f"🏄‍♂️ It's empty! There are approximately {surfer_count} in the water. Go get it!"
    elif surfer_count <= 15:
        msg = f"🤙 Light crowd: {surfer_count} in the water. Plenty of waves to go around."
    elif surfer_count <= 25:
        msg = (
            f"⚠️ You'd be out there with {surfer_count} of your closest friends, "
            "but you could still catch a few."
        )
    else:
        msg = (
            f"❌ Find something else to do today. It's packed: {surfer_count} surfers in the water."
        )

    msg += f"\n💧 Water quality: {water_status or 'unavailable'}"

    payload = {
        "title": "Dawn Patrol",
        "text": msg,
        "actions": [{"name": "Check Forecast", "url": SURFLINE_SPOT_URL}],
    }

    # Good day: light-to-medium crowd and water that's not closed
    if surfer_count is not None and surfer_count <= 25 and water_status in ("Open", "Advisory"):
        payload["actions"].append({"name": "I'm going", "shortcut": GOING_SHORTCUT})

    # KNOWN ISSUE (2026-12): Pushcut accepts imageData (200) but the image never displays,
    # even a 1 KB PNG; images uploaded via PUT /v1/images and referenced by name don't either.
    # Only "image" with a public URL works. The encoding below was verified to decode to a valid
    # JPEG, so the cause appears to be on Pushcut's side. Shrinking keeps the payload small.
    if image_path:
        image = cv.imread(image_path)
        scale = IMAGE_WIDTH / image.shape[1]
        _, jpeg = cv.imencode(".jpg", cv.resize(image, None, fx=scale, fy=scale))
        payload["imageData"] = base64.b64encode(jpeg).decode()

    response = requests.post(endpoint_url, json=payload, headers={"API-Key": api_key})
    print(f"Notification posted with status {response.status_code}")
