"""
This module looks up ocean water quality for one LA County monitoring station.

LA County Public Health publishes its beach status map as a Google My Map.
The map exports as KML (XML), where each station is a <Placemark> and its
status is stored only as the pin color, e.g. styleUrl "#icon-503-F4EB37-labelson".
"""

import colorsys
import xml.etree.ElementTree as ET

import requests

KML_URL = "https://www.google.com/maps/d/kml?mid=1hrin1gMc6ok2dKu9d1i9szZKC6Y&forcekml=1"
NS = {"kml": "http://www.opengis.net/kml/2.2"}


def get_water_status(station_no: str) -> str | None:
    """
    :param: station_no - the station ID shown on the county map, e.g. "SMB-MC2"
    :return: "Open", "Advisory", "Closed", "No recent data", or None if unavailable
    """
    try:
        response = requests.get(KML_URL, timeout=30)
        response.raise_for_status()
        root = ET.fromstring(response.content)
    except (requests.RequestException, ET.ParseError):
        return None

    for placemark in root.iterfind(".//kml:Placemark", NS):
        station = placemark.findtext(".//kml:Data[@name='Station No.']/kml:value", namespaces=NS)
        if station == station_no:
            # "#icon-503-F4EB37-labelson" -> "F4EB37"
            pin_color = placemark.findtext("kml:styleUrl", namespaces=NS).split("-")[2]
            return status_from_color(pin_color)

    return None


def status_from_color(hex_color: str) -> str:
    """
    Classify a pin color by hue, so slightly different shades of the same color
    still match. Legend: green = Open, yellow = Advisory, red = Closed, white = No recent data.
    """
    r, g, b = bytes.fromhex(hex_color)
    hue, saturation, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    hue *= 360

    if saturation < 0.2:
        return "No recent data"
    if hue < 30 or hue >= 300:
        return "Closed"
    if hue < 90:
        return "Advisory"
    return "Open"
