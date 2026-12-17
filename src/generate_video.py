import argparse
import asyncio
import json
import subprocess
import urllib.parse
import urllib.request
from textwrap import wrap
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


def run_ffmpeg(arguments: list[str]) -> None:
    subprocess.run(arguments, check=True)


def download_scene_image(prompt: str, seed: int, path: Path) -> None:
    encoded = urllib.parse.quote(
        f"cinematic editorial technology photography, {prompt}, dramatic lighting, "
        "premium film look, high detail, 8k, no text, no logo"
    )
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=1080&height=1920&seed={seed}&nologo=true&enhance=true"
    )
    with urllib.request.urlopen(url, timeout=90) as response:
        path.write_bytes(response.read())


def escape_filter_text(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "")
        .replace(",", "\\,")
    )


def create_captions(body: str, slug: str, seed: int, output: Path) -> Path:
    words = body.split()
    chunks = [" ".join(words[index:index + 7]) for index in range(0, len(words), 7)]
    duration = 15
    per_chunk = duration / max(len(chunks), 1)
    srt = output / "metadata" / f"{slug}-{seed}.srt"

    def timestamp(seconds: float) -> str:
        millis = int(seconds * 1000)
        hours, remainder = divmod(millis, 3600000)
        minutes, remainder = divmod(remainder, 60000)
        secs, ms = divmod(remainder, 1000)
        return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"

    lines = []
    for index, chunk in enumerate(chunks, start=1):
        start = 3 + index * per_chunk - per_chunk
        end = 3 + index * per_chunk
        lines.extend([str(index), f"{timestamp(start)} --> {timestamp(end)}", chunk, ""])
    srt.write_text("\n".join(lines), encoding="utf-8")
    return srt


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

    scene_dir = output / "scenes"
    scene_dir.mkdir(parents=True, exist_ok=True)
    scenes = [
        f"{title}, wide establishing shot",
        f"{body}, cinematic close-up, expressive visual",
        f"{category} future, premium technology, hopeful conclusion",
    ]
    scene_paths = []
    for index, scene in enumerate(scenes):
        scene_path = scene_dir / f"{slug}-{seed}-scene-{index + 1}.jpg"
        try:
            download_scene_image(scene, seed + index * 47, scene_path)
        except Exception as error:
            print(f"Scene image fallback: {error}")
            scene_path = scene_dir / f"{slug}-{seed}-scene-{index + 1}.jpg"
            subprocess.run([
                "ffmpeg", "-y", "-f", "lavfi",
                "-i", "color=c=#10172A:s=1080x1920:d=1",
                "-frames:v", "1", str(scene_path),
            ], check=True)
        scene_paths.append(scene_path)

    captions = create_captions(body, slug, seed, output)

    formats = [
        ("shorts", "1080", "1920"),
        ("youtube", "1920", "1080"),
    ]
    for folder, width, height in formats:
        video = output / folder / f"{slug}-{seed}.mp4"
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if Path(font).exists() is False:
            font = "DejaVu Sans"
        font_size = 76 if folder == "shorts" else 64
        title_lines = "\\n".join(wrap(title, 24 if folder == "shorts" else 38))
        safe_title = escape_filter_text(title_lines)
        arguments = ["ffmpeg", "-y"]
        for scene_path in scene_paths:
            arguments.extend(["-loop", "1", "-i", str(scene_path)])
        arguments.extend(["-i", str(audio)])

        filters = []
        for index in range(3):
            filters.append(
                f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},zoompan=z='min(zoom+0.0007,1.12)':"
                f"d=150:s={width}x{height}:fps=25,setsar=1,"
                f"fade=t=in:d=0.25[v{index}]"
            )
        subtitle_path = str(captions).replace("\\", "/").replace(":", "\\:")
        filters.append(
            "[v0][v1][v2]concat=n=3:v=1:a=0,"
            f"drawtext=fontfile={font}:text='{safe_title}':"
            f"fontcolor=white:fontsize={font_size}:x=(w-text_w)/2:"
            f"y=h*0.10:box=1:boxcolor=0x050816@0.72:boxborderw=32,"
            f"subtitles='{subtitle_path}':force_style='FontName=DejaVu Sans,"
            "FontSize=32,PrimaryColour=&HFFFFFF&,OutlineColour=&H111827&,"
            "BackColour=&H80000000&,Bold=-1,BorderStyle=4,Outline=2,"
            "Shadow=1,Alignment=2'"
            "[final]"
        )
        arguments.extend([
            "-filter_complex", ";".join(filters),
            "-map", "[final]",
            "-map", "3:a",
            "-t", "18",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(video),
        ])
        run_ffmpeg(arguments)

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
