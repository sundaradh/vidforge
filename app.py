import os
import sys
import json
import uuid
import threading
from flask import Flask, render_template, request, jsonify, send_file, url_for
from werkzeug.utils import secure_filename
from vidforge import VideoFactory, VidForgeConfig, VidForgeError

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'videos')
app.config['SCRIPTS_FOLDER'] = os.path.join('static', 'scripts')

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['SCRIPTS_FOLDER'], exist_ok=True)

# Store job status
jobs = {}

def generate_video_task(job_id, script_data, pexels_key, config_opts):
    try:
        script_path = os.path.join(app.config['SCRIPTS_FOLDER'], f"script_{job_id}.json")
        with open(script_path, 'w') as f:
            json.dump(script_data, f)
        
        output_filename = f"video_{job_id}.mp4"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
        
        config = VidForgeConfig(
            pexels_api_key=pexels_key,
            **config_opts
        )
        factory = VideoFactory(config=config)
        
        factory.create_video(
            script_json_path=script_path,
            output_filename=output_path
        )
        
        jobs[job_id] = {
            "status": "completed",
            "video_url": f"/static/videos/{output_filename}"
        }
        
    except Exception as e:
        jobs[job_id] = {
            "status": "failed",
            "error": str(e)
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/templates')
def templates():
    try:
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'examples', 'script.json')
        with open(script_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify({"example": data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/generate', methods=['POST'])
def generate():
    data = request.json
    
    script_data = data.get('script')
    pexels_key = data.get('pexels_key')
    
    if not script_data:
        return jsonify({"error": "Script data is required"}), 400
        
    if not pexels_key and not os.environ.get('PEXELS_API_KEY'):
        return jsonify({"error": "Pexels API Key is required"}), 400
        
    if not pexels_key:
        pexels_key = os.environ.get('PEXELS_API_KEY')
        
    config_opts = {}
    if data.get('tts_voice'): config_opts['tts_voice'] = data.get('tts_voice')
    if data.get('font_color'): config_opts['font_color'] = data.get('font_color')
    if data.get('fps'): config_opts['fps'] = int(data.get('fps'))
    if data.get('media_type'): config_opts['media_type'] = data.get('media_type')
    if data.get('tts_rate'): config_opts['tts_rate'] = data.get('tts_rate')
    if data.get('tts_pitch'): config_opts['tts_pitch'] = data.get('tts_pitch')
    
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "processing"}
    
    # Run in background
    thread = threading.Thread(target=generate_video_task, args=(job_id, script_data, pexels_key, config_opts))
    thread.daemon = True
    thread.start()
    
    return jsonify({"job_id": job_id, "status": "processing"})

@app.route('/api/status/<job_id>')
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
