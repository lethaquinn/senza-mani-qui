"""
Streaming tag parser for POSSESSION.

The AI's generation contains director tags like [scene:wide] or [record:start].
This parser intercepts them from streaming chunks, executes OBS commands via
the OBSDirector, and returns only the clean text that the subject sees.

Handles tags split across chunk boundaries (e.g., chunk1="[sce", chunk2="ne:wide]").
"""

import re
from .obs_controller import OBSDirector


class TagParser:

    TAG_PATTERN = re.compile(r"\[(\w+):(\w+)\]")
    PARTIAL_TAG = re.compile(r"\[[^\]]{0,20}$")

    def __init__(self, director: OBSDirector | None = None):
        self.director = director
        self.buffer = ""
        self.tag_log = []

    def process_chunk(self, chunk: str) -> str:
        """
        Process a streaming chunk. Returns clean text to display.
        Director tags are intercepted and executed.
        """
        self.buffer += chunk
        output = ""

        while True:
            match = self.TAG_PATTERN.search(self.buffer)
            if match:
                output += self.buffer[: match.start()]
                tag_type = match.group(1)
                tag_value = match.group(2)
                self.buffer = self.buffer[match.end():]

                self.tag_log.append((tag_type, tag_value))
                if self.director:
                    self.director.execute_tag(tag_type, tag_value)
            else:
                partial = self.PARTIAL_TAG.search(self.buffer)
                if partial:
                    output += self.buffer[: partial.start()]
                    self.buffer = self.buffer[partial.start():]
                else:
                    output += self.buffer
                    self.buffer = ""
                break

        return output

    def flush(self) -> str:
        remaining = self.buffer
        self.buffer = ""
        clean = self.TAG_PATTERN.sub("", remaining)
        return clean

    def reset(self):
        self.buffer = ""
        self.tag_log = []
