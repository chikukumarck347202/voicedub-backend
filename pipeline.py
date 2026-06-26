import os
import subprocess
import whisper
from deep_translator import GoogleTranslator
from gtts import gTTS

model = None
def get_model():
    global model
    if model is None:
        model = whisper.load_model("base")
    return model

def run(cmd):
    subprocess.run(cmd, shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def process_video(in_path, out_path, source_lang, target_lang, update):
    base = os.path.splitext(in_path)[0]
    audio_wav = base + "_audio.wav"
    translated_audio = base + "_tts.mp3"

    update(0, 10, 'Extracting audio with ffmpeg')
    run(f'ffmpeg -y -i "{in_path}" -vn -acodec pcm_s16le -ar 16000 -ac 1 "{audio_wav}"')

    update(1, 30, 'Transcribing with Whisper base')
    m = get_model()
    result = m.transcribe(audio_wav, task='transcribe', language=None if source_lang=='auto' else source_lang)
    text = result['text'].strip()

    update(2, 50, 'Translating text')
    if source_lang == 'auto':
        source_lang = result.get('language','en')
    if source_lang!= target_lang and text:
        translated = GoogleTranslator(source=source_lang, target=target_lang).translate(text)
    else:
        translated = text

    update(3, 70, 'Generating voice with gTTS')
    tts = gTTS(translated, lang=target_lang if target_lang in ['hi','en','es','fr','de','pt'] else 'en')
    tts.save(translated_audio)

    update(4, 85, 'Merging audio & video')
    run(f'ffmpeg -y -i "{in_path}" -i "{translated_audio}" -map 0:v -map 1:a -c:v copy -shortest "{out_path}"')

    update(5, 100, 'Complete')
    try:
        os.remove(audio_wav)
        os.remove(translated_audio)
    except: pass
