import os
import uuid
import threading
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from pipeline import process_video

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXT = {'mp4','mov','webm','mkv','avi'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)

jobs = {}

def allowed(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXT

@app.route('/api/dub', methods=['POST'])
def dub():
    if 'video' not in request.files:
        return jsonify({'error':'No video'}), 400
    file = request.files['video']
    source = request.form.get('source','auto')
    target = request.form.get('target','hi')
    if file.filename == '' or not allowed(file.filename):
        return jsonify({'error':'Invalid file'}), 400

    job_id = str(uuid.uuid4())[:8]
    filename = secure_filename(f"{job_id}_{file.filename}")
    in_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(in_path)

    jobs[job_id] = {'status':'queued','progress':0,'step':0,'message':'Queued','output':None}

    def run():
        try:
            def update(step, progress, message):
                jobs[job_id].update({'status':'processing','step':step,'progress':progress,'message':message})
            out_path = os.path.join(OUTPUT_FOLDER, f"{job_id}_dubbed.mp4")
            process_video(in_path, out_path, source, target, update)
            jobs[job_id].update({'status':'done','progress':100,'step':6,'message':'Complete','output':os.path.basename(out_path)})
        except Exception as e:
            jobs[job_id].update({'status':'error','message':str(e)})

    threading.Thread(target=run, daemon=True).start()
    return jsonify({'job_id': job_id})

@app.route('/api/status/<job_id>')
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({'error':'not found'}), 404
    data = {
        'status': job['status'],
        'progress': job['progress'],
        'step_index': job['step'],
        'message': job['message']
    }
    if job['status'] == 'done':
        data['download_url'] = f"/download/{job['output']}"
    return jsonify(data)

@app.route('/download/<path:filename>')
def download(filename):
    return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=True)

@app.route('/')
def home():
    return 'VoiceDub AI backend running'

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
