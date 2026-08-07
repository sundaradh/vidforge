import os
import sys
import json
import uuid
import threading
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, jsonify, send_from_directory
from vidforge import VideoFactory, VidForgeConfig

app = Flask(__name__)

# Use the user's current working directory for output so it's not written into site-packages
USER_CWD = os.getcwd()
app.config['UPLOAD_FOLDER'] = os.path.join(USER_CWD, 'vidforge_output', 'videos')
app.config['SCRIPTS_FOLDER'] = os.path.join(USER_CWD, 'vidforge_output', 'scripts')
app.config['MUSIC_FOLDER'] = os.path.join(USER_CWD, 'vidforge_output', 'music')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['SCRIPTS_FOLDER'], exist_ok=True)
os.makedirs(app.config['MUSIC_FOLDER'], exist_ok=True)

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
            "video_url": f"/videos/{output_filename}"
        }
        
    except Exception as e:
        jobs[job_id] = {
            "status": "failed",
            "error": str(e)
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/videos/<path:filename>')
def serve_video(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/upload_music', methods=['POST'])
def upload_music():
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    allowed = {'.mp3', '.wav', '.ogg', '.m4a', '.aac'}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        return jsonify({"error": f"Unsupported format: {ext}"}), 400
    
    filename = secure_filename(f"bgm_{uuid.uuid4().hex[:8]}{ext}")
    filepath = os.path.join(app.config['MUSIC_FOLDER'], filename)
    file.save(filepath)
    
    return jsonify({"path": filepath, "filename": file.filename})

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
    if data.get('bg_music_path'): config_opts['bg_music_path'] = data.get('bg_music_path')
    if data.get('bg_music_volume'): config_opts['bg_music_volume'] = float(data.get('bg_music_volume'))
    if data.get('font_size'): config_opts['font_size'] = int(data.get('font_size'))
    if data.get('stroke_width'): config_opts['stroke_width'] = int(data.get('stroke_width'))
    if data.get('words_per_subtitle'): config_opts['words_per_subtitle'] = int(data.get('words_per_subtitle'))
    if data.get('text_box_opacity'): config_opts['text_box_opacity'] = float(data.get('text_box_opacity'))
    if data.get('bg_color_filter'): config_opts['bg_color_filter'] = float(data.get('bg_color_filter'))
    
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "processing"}
    
    thread = threading.Thread(target=generate_video_task, args=(job_id, script_data, pexels_key, config_opts))
    thread.daemon = True
    thread.start()
    
    return jsonify({"job_id": job_id, "status": "processing"})

def generate_bulk_task(job_id, scripts, pexels_key, config_opts):
    results = []
    total = len(scripts)
    for idx, script_data in enumerate(scripts):
        jobs[job_id] = {"status": f"processing {idx+1}/{total}", "progress": f"{idx+1}/{total}"}
        try:
            sub_id = f"{job_id}_{idx}"
            script_path = os.path.join(app.config['SCRIPTS_FOLDER'], f"script_{sub_id}.json")
            with open(script_path, 'w') as f:
                json.dump(script_data, f)
            
            output_filename = f"video_{sub_id}.mp4"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            
            config = VidForgeConfig(pexels_api_key=pexels_key, **config_opts)
            factory = VideoFactory(config=config)
            factory.create_video(script_json_path=script_path, output_filename=output_path)
            
            results.append({"status": "success", "video_url": f"/videos/{output_filename}"})
        except Exception as e:
            results.append({"status": "failed", "error": str(e)})
            
    jobs[job_id] = {"status": "completed_bulk", "results": results}

@app.route('/api/generate_bulk', methods=['POST'])
def generate_bulk():
    data = request.json
    scripts = data.get('scripts')
    pexels_key = data.get('pexels_key')
    
    if not scripts or not isinstance(scripts, list):
        return jsonify({"error": "An array of scripts is required"}), 400
        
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
    if data.get('bg_music_path'): config_opts['bg_music_path'] = data.get('bg_music_path')
    if data.get('bg_music_volume'): config_opts['bg_music_volume'] = float(data.get('bg_music_volume'))
    if data.get('font_size'): config_opts['font_size'] = int(data.get('font_size'))
    if data.get('stroke_width'): config_opts['stroke_width'] = int(data.get('stroke_width'))
    if data.get('words_per_subtitle'): config_opts['words_per_subtitle'] = int(data.get('words_per_subtitle'))
    if data.get('text_box_opacity'): config_opts['text_box_opacity'] = float(data.get('text_box_opacity'))
    if data.get('bg_color_filter'): config_opts['bg_color_filter'] = float(data.get('bg_color_filter'))
    
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "queued"}
    
    thread = threading.Thread(target=generate_bulk_task, args=(job_id, scripts, pexels_key, config_opts))
    thread.daemon = True
    thread.start()
    
    return jsonify({"job_id": job_id, "status": "queued"})

@app.route('/api/status/<job_id>')
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)

def main():
    print(f"Starting VidForge Web Server on http://localhost:8080")
    print(f"Output files will be saved to: {os.path.join(USER_CWD, 'vidforge_output')}")
    app.run(host='0.0.0.0', port=8080, debug=False)

if __name__ == '__main__':
    main()
