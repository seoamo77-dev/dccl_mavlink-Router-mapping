from flask import Flask, jsonify, render_template_string
from pymavlink import mavutil
import threading
import math
import time

app = Flask(__name__)

DRONE_NAME = "DRONE-01"

latest_data = {
    "lat": 35.12,
    "lon": 126.93,
    "alt": 0,
    "hdg": 0,
    "speed": 0
}

def mavlink_thread():
    global latest_data

    while True:
        try:
            print("Mission Planner UDP 연결 시도 중...")
            master = mavutil.mavlink_connection('udp:127.0.0.1:14550')

            master.wait_heartbeat(timeout=10)
            print("Heartbeat 수신 완료 - UDP 연결 성공")

            while True:
                msg = master.recv_match(
                    type='GLOBAL_POSITION_INT',
                    blocking=False
                )

                if msg is None:
                    time.sleep(0.05)
                    continue

                lat = msg.lat / 1e7
                lon = msg.lon / 1e7
                alt = msg.relative_alt / 1000
                hdg = msg.hdg / 100 if msg.hdg != 65535 else 0

                vx = msg.vx / 100
                vy = msg.vy / 100
                speed = math.sqrt(vx**2 + vy**2)

                latest_data = {
                    "lat": lat,
                    "lon": lon,
                    "alt": alt,
                    "hdg": hdg,
                    "speed": speed
                }

        except Exception as e:
            print("UDP 연결 끊김... 3초 후 재시도")
            time.sleep(3)

threading.Thread(target=mavlink_thread, daemon=True).start()

@app.route('/')
def index():
    return render_template_string(f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<title>실시간 드론 관제 (UDP 안정형)</title>

<link rel="stylesheet" href="https://unpkg.com/leaflet/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet-rotatedmarker/leaflet.rotatedMarker.js"></script>

</head>
<body>

<div id="map" style="width:100%; height:100vh;"></div>

<script>

var map = L.map('map').setView([35.12, 126.93], 18);

L.tileLayer('https://{{s}}.tile.openstreetmap.fr/hot/{{z}}/{{x}}/{{y}}.png', {{
    attribution: '© OpenStreetMap contributors'
}}).addTo(map);

// ✈ 드론 SVG 아이콘
var droneIcon = L.divIcon({{
    className: '',
    html: `
    <svg width="40" height="40" viewBox="0 0 100 100">
        <g fill="#007bff">
            <circle cx="20" cy="20" r="12"/>
            <circle cx="80" cy="20" r="12"/>
            <circle cx="20" cy="80" r="12"/>
            <circle cx="80" cy="80" r="12"/>
            <rect x="35" y="35" width="30" height="30" rx="5"/>
            <polygon points="50,5 60,25 40,25" fill="#ff0000"/>
        </g>
    </svg>
    `,
    iconSize: [40, 40],
    iconAnchor: [20, 20]
}});

var marker = L.marker([35.12, 126.93], {{
    icon: droneIcon,
    rotationAngle: 0
}}).addTo(map);

marker.bindTooltip("", {{
    permanent: true,
    direction: "right",
    offset: [25, 0]
}}).openTooltip();

var polyline = L.polyline([], {{color: 'blue'}}).addTo(map);

function updatePosition() {{
    fetch('/gps')
    .then(response => response.json())
    .then(data => {{

        var latlng = [data.lat, data.lon];

        marker.setLatLng(latlng);
        marker.setRotationAngle(data.hdg);

        marker.setTooltipContent(
            "<b>{DRONE_NAME}</b><br>" +
            "고도: " + data.alt.toFixed(1) + " m<br>" +
            "속도: " + data.speed.toFixed(1) + " m/s<br>" +
            "방향: " + data.hdg.toFixed(1) + "°"
        );

        polyline.addLatLng(latlng);
        map.panTo(latlng);
    }});
}}

setInterval(updatePosition, 1000);

</script>

</body>
</html>
""")

@app.route('/gps')
def gps():
    return jsonify(latest_data)

if __name__ == '__main__':
    app.run(debug=False)