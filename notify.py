"""
This module supports firing a push notification via Pushcut providing users
with a helpful notification about surfer count and water quality.
"""

import requests


def send_notification(surfer_count, water_status, api_key, endpoint_url):
    if water_status == "Closed":
        msg = "🚫 Water's closed today - contaminated. Stay out."
    elif surfer_count is None:
        msg = "Could not get surfer count this morning. Check stream for issues."
    elif surfer_count <= 20:
        msg = f"🏄‍♂️ It's empty! There are approximately {surfer_count} in the water. Go get it!"
    elif surfer_count <= 50:
        msg = (
            f"⚠️ You'd be out there with {surfer_count} of your closest friends, "
            "but you could still catch a few."
        )
    else:
        msg = (
            f"❌ Find something else to do today. It's packed: {surfer_count} surfers in the water."
        )

    msg += f"\n💧 Water quality: {water_status or 'unavailable'}"

    response = requests.post(endpoint_url, json={"text": msg}, headers={"API-Key": api_key})
    print(f"Notification posted with status {response.status_code}")
