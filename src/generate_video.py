import argparse
import asyncio
import json
from pathlib import Path

import edge_tts


async def synthesize(text: str, audio_path: Path, voice: str) -> None:
    try:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(audio_path))
    except Exception:
        import subprocess

        wav_path = audio_path.with_suffix(".wav")
        subprocess.run(
            ["espeak-ng", "-v", "tr", "-s", "155", "-w", str(wav_path), text],
            check=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav_path), str(audio_path)],
            check=True,
        )
        wav_path.unlink(missing_ok=True)


def run_ffmpeg(script: str) -> None:
    import subprocess

    subprocess.run(script, shell=True, check=True)


def generate(title: str, body: str, category: str, seed: int) -> None:
    output = Path("output")
    (output / "shorts").mkdir(parents=True, exist_ok=True)
    (output / "youtube").mkdir(parents=True, exist_ok=True)
    (output / "metadata").mkdir(parents=True, exist_ok=True)

    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in title).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    audio = output / f"{slug}-{seed}.mp3"
    voice = "tr-TR-AhmetNeural"
    narration = f"{title}. {body}"
    asyncio.run(synthesize(narration, audio, voice))

    metadata = {
        "title": title,
        "description": body,
        "category": category,
        "hashtags": ["#teknoloji", "#youtube", "#kisa", "#ogren"],
    }
    (output / "metadata" / f"{slug}-{seed}.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    colors = ["#0f172a", "#1e1b4b", "#172554", "#064e3b"]
    color = colors[seed % len(colors)]
    safe_title = title.replace("'", "").replace(":", "-")
    safe_body = body.replace("'", "").replace(":", "-")

    formats = [
        ("shorts", "1080", "1920"),
        ("youtube", "1920", "1080"),
    ]
    for folder, width, height in formats:
        video = output / folder / f"{slug}-{seed}.mp4"
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if Path(font).exists() is False:
            font = "DejaVu Sans"
        command = (
            f'ffmpeg -y -i "{audio}" -f lavfi -i '
            f'"color=c={color}:s={width}x{height}:d=18" '
            f'-vf "drawtext=fontfile={font}:text={safe_title}:'
            f'fontcolor=white:fontsize=70:x=(w-text_w)/2:y=h*0.28:'
            f'box=1:boxcolor=black@0.65:boxborderw=30,'
            f'drawtext=fontfile={font}:text={safe_body}:'
            f'fontcolor=white:fontsize=42:x=(w-text_w)/2:y=h*0.58:'
            f'box=1:boxcolor=black@0.55:boxborderw=24" '
            f'-c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "{video}"'
        )
        run_ffmpeg(command)

    print(json.dumps(metadata, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title")
    parser.add_argument("--body")
    parser.add_argument("--category", default="teknoloji")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    generate(args.title, args.body, args.category, args.seed)


if __name__ == "__main__":
    main()
