"""faster-whisper small, word timestamps: python3 wh.py in.wav out.json"""
import json, sys
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=4)
segs, info = m.transcribe(sys.argv[1], language='el', word_timestamps=True, beam_size=5, vad_filter=False)
off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
out = [dict(start=s.start + off, end=s.end + off, text=s.text, words=[dict(w=w.word, s=w.start + off, e=w.end + off, p=w.probability) for w in s.words]) for s in segs]
if len(sys.argv) > 3: out = [w for s in out for w in s['words']]          # a slice: flat list of words in take time
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False)
print('done', len(out))
