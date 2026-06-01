# Architecture

## System Overview

```
Phone (subject)          Computer                    OBS Studio
     |                      |                           |
     |--- WiFi ------------>|                           |
     |    HTTP POST /chat   |                           |
     |                      |--- Anthropic API -------->|
     |                      |<-- streaming response ----|
     |                      |                           |
     |                      |--- parse tags ----------->|
     |                      |    [scene:wide]           |
     |                      |    [scene:collar]         |
     |                      |    [scene:hands]          |
     |                      |    [record:start]         |
     |                      |    OBS WebSocket          |
     |                      |                           |
     |<-- SSE (clean text) -|                           |
     |    (no tags visible) |                           |
```

## Components

### `pipeline/server.py` — Web Server
- Serves a minimal mobile-first chat interface
- Handles `/chat` POST endpoint with Server-Sent Events (SSE) streaming
- Manages conversation history with prompt caching
- Loads system prompt, director mode instructions, and context files from configurable paths

### `pipeline/tag_parser.py` — Streaming Tag Parser
- Intercepts director tags (`[scene:wide]`, `[record:start]`, etc.) from the AI's streaming output
- Handles tags split across chunk boundaries (e.g., `[sce` + `ne:wide]`)
- Returns only clean text to the subject — tags are never displayed
- Maintains a log of all executed tags for debugging

### `pipeline/obs_controller.py` — OBS Controller
- Controls OBS Studio via WebSocket (obsws-python)
- Scene switching: maps tag values to OBS scene names
- Recording: start/stop via tags
- Graceful failure: if OBS is unreachable, the chat continues without camera control

## Data Flow

1. Subject types on phone browser
2. Server adds message to conversation history
3. Server calls Anthropic API with streaming
4. Each streamed chunk passes through TagParser
5. TagParser extracts director tags -> OBSDirector executes them
6. Clean text (tags removed) is sent to phone via SSE
7. Subject sees only the text. Camera moves invisibly.

## Production Mode

The pipeline supports two modes:

- **With OBS** (`python -m pipeline`): Tags are parsed and executed as live OBS scene switches via WebSocket. Designed for real-time camera control.
- **Without OBS** (`python -m pipeline --no-obs`): Tags are parsed and logged to CSV with millisecond timestamps, but not executed. The chat interface works identically.

POSSESSION was filmed in `--no-obs` mode. The subject's phone recorded 4K video on a fixed tripod while simultaneously displaying the chat interface. Director tags were logged and used as post-production editing guides — aligned with the subject's body movements to determine cut points.

## Why This Architecture

The key constraint: **the subject must not see the director tags.** If she sees `[collarbone]` appear on screen, the illusion breaks — she becomes aware of being filmed rather than being present.

Server-Sent Events (SSE) allow real-time streaming of the AI's response to the phone. The tag parser sits between the API stream and the SSE output, intercepting tags before they reach the subject's screen.

The HTTP server uses Python's stdlib `http.server` — no framework dependencies. The entire pipeline is three files and runs on a single machine.
