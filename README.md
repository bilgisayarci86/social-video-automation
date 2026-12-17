# Social Video Automation

Automated, no-license-cost pipeline for producing short Turkish technology and learning videos for YouTube Shorts, Instagram Reels and TikTok.

## Features

- Daily scheduled generation windows (5 attempts per day)
- Vertical 9:16 and horizontal 16:9 outputs
- Microsoft Edge neural TTS
- FFmpeg rendering
- GitHub Actions artifact retention
- Topic rotation

## Local setup

```bash
python -m pip install -r requirements.txt
python src/generate_video.py --title "Teknolojide bu hafta" --body "Yapay zekada yeni gelismeler..." --seed 1
```

## GitHub Actions

The workflow runs five times per day and uploads one or more MP4 render artifacts. Configure a YouTube/Meta/TikTok upload integration later with repository secrets.

## Output folders

- `output/shorts/*.mp4`
- `output/youtube/*.mp4`
- `output/metadata/*.json`
