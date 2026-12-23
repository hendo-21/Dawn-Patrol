import os
import json
import numpy as np
import time

from roboflow import Roboflow
from dotenv import load_dotenv
from config import (
    FRAME_CAP_COUNT,
    FRAME_INTERVAL_S,
    SURF_ZONE_FILENAME,
    BEACH_STATION,
    PUSHCUT_URL,
    ROBOFLOW_WORKSPACE,
    ROBOFLOW_PROJECT,
    ROBOFLOW_MODEL_VERSION,
)
from capture import capture_frame
from detect import detect_surfers, create_mask
from notify import send_notification
from water import get_water_status


load_dotenv()
STREAM_URL = os.getenv("STREAM_URL")
# Read the polygon outlining the surf zone (the area where surfers are counted)
with open(f"frames/{SURF_ZONE_FILENAME}", "r") as file:
    data = json.load(file)

# Get the polygon points and convert to numpy array for use in fillPoly()
# Open CV method fillPoly() precondition dtype must be signed 32bit int
points = data["shapes"][0]["points"]
SURF_ZONE = np.array(points, dtype=np.int32)

# Load Roboflow trained model
rf = Roboflow(api_key=os.getenv("ROBOFLOW_API_KEY"))
project = rf.workspace(ROBOFLOW_WORKSPACE).project(ROBOFLOW_PROJECT)
trained_models = project.version(ROBOFLOW_MODEL_VERSION).models()
if not trained_models:
    raise RuntimeError(f"No trained models found for version {ROBOFLOW_MODEL_VERSION}.")
model = trained_models[0]


def main():
    water_status = get_water_status(BEACH_STATION)
    surfer_count = None if water_status == "Closed" else aggregate_surfer_counts()
    send_notification(
        surfer_count,
        water_status,
        os.getenv("PUSHCUT_API_KEY"),
        PUSHCUT_URL,
    )


def capture_and_count():
    # Return None if .env not setup with URL
    if not STREAM_URL:
        print("Could not fetch stream URL.")
        return None

    frame = capture_frame(STREAM_URL)
    if frame is None:
        return None

    # Mask the frame to define region of interest, then run surfer detection
    masked_frame = create_mask(frame, SURF_ZONE)
    return detect_surfers(masked_frame, SURF_ZONE, model)


def aggregate_surfer_counts():
    # Capture 1 frame every FRAME_INTERVAL_S seconds
    frame_count = 0
    counts = []
    while frame_count < FRAME_CAP_COUNT:
        # Return None if there's an issue with frame capture
        result = capture_and_count()
        if result is None:
            return None

        counts.append(result)
        frame_count += 1
        time.sleep(FRAME_INTERVAL_S)

    # Avg surfer count to reduce noise
    return int(sum(counts) / frame_count)


if __name__ == "__main__":
    main()
