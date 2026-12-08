"""Kazakh voiceover via edge-tts with word timings -> claude_ad/voice.mp3, claude_ad/words.json"""
import asyncio, json, os, certifi
certifi.where = lambda: os.environ.get("SSL_CERT_FILE", "/root/.ccr/ca-bundle.crt")  # agent proxy CA
import edge_tts
TEXT = open('claude_ad/script_tts.txt', encoding='utf-8').read().strip()
async def main():
    c = edge_tts.Communicate(TEXT, 'kk-KZ-DauletNeural', rate='+10%', pitch='+0Hz', boundary='WordBoundary', proxy=os.environ.get('HTTPS_PROXY'))
    words = []
    with open('claude_ad/voice.mp3', 'wb') as f:
        async for ch in c.stream():
            if ch['type'] == 'audio': f.write(ch['data'])
            elif ch['type'] == 'WordBoundary':
                words.append({'w': ch['text'], 'start': ch['offset'] / 1e7, 'end': (ch['offset'] + ch['duration']) / 1e7})
    json.dump(words, open('claude_ad/words.json', 'w'), ensure_ascii=False, indent=0)
    print(len(words), words[-1])
asyncio.run(main())
