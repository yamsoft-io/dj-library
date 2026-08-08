# Beatport CSV import

Use a CSV manifest to import Beatport purchase metadata into your catalog without uploading audio files.

## Template

```csv
beatport_id,title,artist,bpm,musical_key,genre,isrc,purchase_date
12345678,Track Name,Artist Name,128,4A,Techno,USXXX1234567,2025-01-15
```

## Columns

| Column | Required | Notes |
|---|---|---|
| `beatport_id` | Yes (if no `location`) | Stored as `beatport:track:{id}` URI |
| `title` | Recommended | Track title |
| `artist` | Recommended | Artist name |
| `bpm` | Optional | Numeric BPM |
| `musical_key` | Optional | Camelot or musical key |
| `genre` | Optional | Genre label |
| `isrc` | Optional | ISRC for cross-platform matching |
| `purchase_date` | Optional | Stored in location metadata |
| `location` / `path` | Optional | Local file path if you also have downloads on disk |

## How to import

1. Download the template from **Sources → Import Beatport purchases (CSV)** in the web app.
2. Fill in your purchase metadata.
3. Upload the CSV — the API stores metadata only.

For local Beatport download folders with full librosa analysis, use the desktop companion:

```bash
djlib agent sync --folder ~/Music/Beatport --token <your-jwt>
```
