import sys
import time
import subprocess
import threading
import cv2
from datetime import datetime
from picamera2 import Picamera2
from picamera2.encoders import H264Encoder
from flask import Flask, Response

app = Flask(__name__)

# Initialize Picamera2
picam2 = Picamera2()
print("global camera info")
print(picam2.global_camera_info())
print("end of global camera info")

def configure_camera(width, height, fps):
    # config = picam2.create_video_configuration(
    #     main={"size": (width, height)},
    #     controls={"FrameRate": fps}
    # )
    config = picam2.create_video_configuration(
        main={"size": (width, height), "format": "RGB888"},
        controls={"FrameRate": fps}
    )
    picam2.configure(config)

def generate_stream():
    while True:
        # Capture a frame
        frame = picam2.capture_array()
        # print("Frame shape:", frame.shape)  # Should be (height, width, 3) for RGB
        # frame = cv2.cvtColor(frame, cv2.COLOR_YUV2RGB)
        if frame is not None:
            _, jpeg = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
        else:
            print("Failed to capture frame")

@app.route('/')
def index():
    return "<h1>Camera Stream</h1><img src='/stream' width='640' height='480'>"

@app.route('/stream')
def stream():
    return Response(generate_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')

def start_flask_server():
    app.run(host='0.0.0.0', port=8000, threaded=True)

def record_video(raw_file, mp4_file, fps, duration):
    # Configure encoder
    encoder = H264Encoder(bitrate=1000000, framerate=fps)  # For better quality

    # Start recording
    picam2.set_controls({"FrameRate": fps})
    print("camera info")
    print(picam2.camera_controls)
    print("end of camera info")
    picam2.start_recording(encoder, raw_file)
    print(f"Recording video for {duration} seconds...")
    time.sleep(duration)
    picam2.stop_recording()

    # Convert to MP4 using ffmpeg
    # print(f"Converting {raw_file} to {mp4_file}...")
    # subprocess.run(["ffmpeg", "-y", "-i", raw_file, "-c:v", "copy", mp4_file])
    # print(f"Video saved as {mp4_file}")

def main(width=640, height=480, fps=30, duration=60):
    try:
        # Configure the camera
        configure_camera(width, height, fps)
        picam2.start()

        # Temporary output files with datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        raw_file = f"output_video_{timestamp}.h264"
        mp4_file = f"output_video_{timestamp}.mp4"

        # Start Flask server for streaming
        flask_thread = threading.Thread(target=start_flask_server)
        flask_thread.daemon = True
        flask_thread.start()

        # Start video recording
        record_video(raw_file, mp4_file, fps, duration)

        picam2.stop()

    except Exception as e:
        print("An error occurred:", e)

if __name__ == "__main__":
    width, height = 640, 480  # Default resolution
    fps = 30  # Default frame rate
    duration = 60  # Default duration

    # Parse command-line arguments
    if len(sys.argv) > 3:
        try:
            width = int(sys.argv[1])
            height = int(sys.argv[2])
            fps = int(sys.argv[3])
        except ValueError:
            print("Invalid input, using default values.")

    main(width, height, fps, duration)