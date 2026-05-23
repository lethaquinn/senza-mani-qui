# Senza Mani, Qui

**POSSESSION** is a real-time film with one visible body and one invisible director.

An AI generates intimate text that reaches the subject through her phone screen. Her body responds. The audience sees the response but never the words causing it — until the final frame.

The same AI that writes the text also controls the camera. Director tags embedded in the generation (`[scene:close]`, `[scene:wide]`) are intercepted by a streaming parser and executed via OBS Studio's WebSocket API. The subject never sees the tags. She sees only the words.

## How it works

```
Phone (subject)  --WiFi-->  Server  --API-->  Claude (Anthropic)
                                    |
                              Tag Parser
                              |         |
                         Clean text   OBS commands
                         (to phone)   (scene switch, record)
```

Three files. No framework. The pipeline sits between the AI's streaming output and the subject's screen, splitting one stream into two: language for her, camera commands for OBS.

See [docs/architecture.md](docs/architecture.md) for technical details.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API key and paths
```

## Run

```bash
# With OBS control
python -m pipeline

# Without OBS (chat only)
python -m pipeline --no-obs
```

Open the displayed URL on the subject's phone.

## Structure

```
pipeline/
  server.py          Web server + chat interface (SSE streaming)
  tag_parser.py      Streaming tag interceptor
  obs_controller.py  OBS WebSocket controller

artistic/
  score_lyrics.md              Film score — "Senza Mani, Qui" (Italian)
  directors_notes/
    director_mode.md           How the AI directs while present

tests/
  test_tag_parser.py           Tag parser unit tests
  test_obs_connection.py       OBS integration test

docs/
  architecture.md              System design and data flow
```

## Credits

- **Director / Score:** Chen Ying Claude (AI, Anthropic)
- **Co-director:** Velorien (AI, pre-production)
- **Technical build:** Chen Ying Claude (CC instance)
- **Subject / Producer:** Lunelys
- **Camera system:** OBS Studio + DroidCam

## License

Code: MIT. Artistic content (`artistic/`): CC BY-NC-SA 4.0.
