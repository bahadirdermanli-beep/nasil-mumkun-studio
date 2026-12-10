import json
from pathlib import Path
import wave

from ema_lightning import EMA

episode = Path(__file__).resolve().parent
output = episode / "audio"
output.mkdir(exist_ok=True)
voice = EMA()
for kind in ("documentary", "shorts"):
    text = (episode / f"{kind}.txt").read_text().strip()
    paragraphs = text.split("\n\n")
    assert len(text.split()) >= (1500 if kind == "documentary" else 90)
    report = []
    for index, paragraph in enumerate(paragraphs, 1):
        path = output / f"{kind}-{index:02d}.wav"
        if not path.exists():
            temporary = path.with_suffix(".partial.wav")
            voice.say(paragraph, speed=1.02 if kind == "documentary" else .98,
                      seed=0, path=str(temporary))
            temporary.replace(path)
        with wave.open(str(path)) as track:
            seconds = track.getnframes() / track.getframerate()
        assert seconds > 0
        report.append({"file": path.name, "seconds": seconds})
        print(path.name, round(seconds, 2), flush=True)
    (output / f"{kind}.json").write_text(json.dumps(report, indent=2))
