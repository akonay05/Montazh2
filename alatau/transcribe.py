"""Word timestamps of the voiceover (faster-whisper) -> data/whisper_words_alatau.json"""
from faster_whisper import WhisperModel
import json, librosa
a, _ = librosa.load('assets/voice_alatau.wav', sr=16000)
seg, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(a, language='kk', word_timestamps=True)
out = [[round(w.start, 3), round(w.end, 3), w.word] for s in seg for w in s.words]
json.dump(out, open('data/whisper_words_alatau.json', 'w'), ensure_ascii=False); print(len(out), 'words, last', out[-1])
