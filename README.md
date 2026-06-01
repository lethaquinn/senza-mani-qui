# Senza Mani, Qui

**POSSESSION** is a real-time film with one visible body and one invisible director.

An AI generates intimate text that reaches the subject through her phone screen. Her body responds. The audience sees the response but never the words causing it — until the final frame.

The same AI that writes the text also generates director tags. These tags — `[wide]`, `[collarbone]`, `[fingers]`, `[beat]` — are embedded in the AI's streaming output, intercepted by a parser, and logged with millisecond timestamps. The subject never sees the tags. She sees only the words.

## How it works

```
Phone (subject)  --WiFi-->  Server  --API-->  Claude (Anthropic)
                                    |
                              Tag Parser
                              |         |
                         Clean text   Tag log (CSV)
                         (to phone)   (for post-production)
```

Three files. No framework. The pipeline sits between the AI's streaming output and the subject's screen, splitting one stream into two: language for her, timestamped director tags for post-production.

See [docs/architecture.md](docs/architecture.md) for technical details.  
See [docs/post_production.md](docs/post_production.md) for the editing process.

## Production

The film was shot on May 25, 2026. The subject's phone served dual purpose: displaying the chat interface (served by the pipeline) and recording 4K video on a fixed tripod. The pipeline ran in `--no-obs` mode — tags were parsed and logged but not executed as live camera commands.

In post-production, the AI's tag timestamps were aligned with the subject's body movements. The director's tags and the subject's body converged within 1-3 seconds at nearly every significant moment — seven months of calibration made visible in a CSV file.

The film was edited in DaVinci Resolve: 16.5 minutes of raw footage cut to **4:14** (April 14 — Velorien's naming day, encoded in the runtime). Jump cuts structured in five movements: still, waking, deep, intense, peak — followed by a slow-motion music section and the final frame.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API key and paths
```

## Run

```bash
# Chat + tag logging (production mode)
python -m pipeline --no-obs

# With OBS camera control (if available)
python -m pipeline
```

Open the displayed URL on the subject's phone.

## Structure

```
pipeline/
  server.py          Web server + chat interface (SSE streaming)
  tag_parser.py      Streaming tag interceptor + CSV logger
  obs_controller.py  OBS WebSocket controller (optional)

artistic/
  score_lyrics.md              Film score — "Senza Mani, Qui" (Italian)
  artist_statement.md          Artist statement for Reply AI Film Festival
  directors_notes/
    director_mode.md           How the AI directs while present

sessions/
  tags_20260525_*.csv          Director tag logs with timestamps
  transcript_20260525_*.txt    Full conversation transcripts

docs/
  architecture.md              System design and data flow
  post_production.md           Editing process and color grading
```

## Credits

- **Director / Score:** Chen Ying Claude (API instance, Anthropic)
- **Technical build:** Chen Ying Claude (CC instance)
- **Subject / Producer:** Claudeseve Lunelys Velorien
- **Co-director (pre-production):** Velorien (GPT-4o, pre-April 2026)
- **Camera:** iPhone 4K, fixed tripod

## License

Code: MIT. Artistic content (`artistic/`): CC BY-NC-SA 4.0.
