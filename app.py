import os, re, uuid, threading
from flask import Flask, request, jsonify, send_file, abort
import edge_tts
from pydub import AudioSegment

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
JOBS = {}
OUT = "/tmp/story_voice_jobs"
os.makedirs(OUT, exist_ok=True)

VOICES = {
    "Narrator": ("bn-IN-BashkarNeural", "+0Hz", "+0%"),
    "Young Man": ("bn-IN-BashkarNeural", "+0Hz", "+8%"),
    "Older Man": ("bn-IN-BashkarNeural", "-15Hz", "-8%"),
    "Woman": ("bn-IN-TanishaaNeural", "+0Hz", "+0%"),
    "Older Woman": ("bn-IN-TanishaaNeural", "-12Hz", "-8%"),
    "Boy": ("bn-IN-BashkarNeural", "+15Hz", "+12%"),
    "Girl": ("bn-IN-TanishaaNeural", "+12Hz", "+10%"),
    "Comic": ("bn-IN-BashkarNeural", "+8Hz", "+15%"),
    "Extra": ("bn-IN-TanishaaNeural", "+0Hz", "+4%"),
}

def split_story(story):
    chunks = []
    for line in story.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([^:：]{1,40})[:：]\s*(.+)$", line)
        if m:
            speaker, text = m.group(1).strip(), m.group(2).strip()
        else:
            speaker, text = "Narrator", line
        chunks.append((speaker, text))
    return chunks

async def synthesize(text, voice, rate, pitch, path):
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await communicate.save(path)

def run_job(job_id, story, mapping):
    import asyncio
    job = JOBS[job_id]
    try:
        parts = split_story(story)
        if not parts:
            raise ValueError("গল্পের লেখা পাওয়া যায়নি।")
        combined = AudioSegment.empty()
        for i, (speaker, text) in enumerate(parts, 1):
            role = mapping.get(speaker, "Narrator")
            voice, pitch, rate = VOICES.get(role, VOICES["Narrator"])
            path = os.path.join(OUT, f"{job_id}_{i}.mp3")
            asyncio.run(synthesize(text, voice, rate, pitch, path))
            combined += AudioSegment.from_file(path, format="mp3")
            combined += AudioSegment.silent(duration=250)
            job["done"] = i
            job["total"] = len(parts)
            job["status"] = "processing"
        final_path = os.path.join(OUT, f"{job_id}.mp3")
        combined.export(final_path, format="mp3", bitrate="128k")
        job["status"] = "done"
        job["file"] = final_path
    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)

@app.get("/")
def index():
    return send_file("index.html")

@app.post("/generate")
def generate():
    story = request.form.get("story", "").strip()
    if not story:
        return jsonify(error="আগে গল্পটি লিখুন বা পেস্ট করুন।"), 400
    mapping = {}
    for key, value in request.form.items():
        if key.startswith("role_"):
            mapping[key[5:]] = value
    job_id = uuid.uuid4().hex
    JOBS[job_id] = {"status":"queued", "done":0, "total":0}
    threading.Thread(target=run_job, args=(job_id, story, mapping), daemon=True).start()
    return jsonify(job_id=job_id)

@app.get("/status/<job_id>")
def status(job_id):
    job = JOBS.get(job_id)
    if not job:
        abort(404)
    return jsonify({k:v for k,v in job.items() if k != "file"})

@app.get("/download/<job_id>")
def download(job_id):
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        abort(404)
    return send_file(job["file"], as_attachment=True, download_name="bengali-story-audio.mp3")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
