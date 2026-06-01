"""
Streaming tag parser for POSSESSION.

Supports two tag formats:
  - v3 director marks: [collarbone] [fingers] [wide] [beat]
  - v2 legacy: [scene:wide] [record:start]

Tags are stripped before display and logged with timestamps for post-production.
"""

import csv
import re
from datetime import datetime
from pathlib import Path

from .obs_controller import OBSDirector

DIRECTOR_TAGS = {"collarbone", "fingers", "wide", "beat"}


class TagParser:

    TAG_PATTERN = re.compile(r"\[(\w+)(?::(\w+))?\]")
    PARTIAL_TAG = re.compile(r"\[[^\]]{0,20}$")

    def __init__(self, director: OBSDirector | None = None, log_path: Path | None = None):
        self.director = director
        self.buffer = ""
        self.tag_log = []
        self._log_file = None
        self._csv_writer = None
        if log_path:
            self._log_file = open(log_path, "a", newline="", encoding="utf-8")
            self._csv_writer = csv.writer(self._log_file)

    def _is_tag(self, match: re.Match) -> bool:
        word = match.group(1)
        value = match.group(2)
        if word in DIRECTOR_TAGS:
            return True
        if value is not None:
            return True
        return False

    def process_chunk(self, chunk: str) -> str:
        self.buffer += chunk
        output = ""

        while True:
            match = self.TAG_PATTERN.search(self.buffer)
            if match and self._is_tag(match):
                output += self.buffer[: match.start()]
                tag_type = match.group(1)
                tag_value = match.group(2) or ""
                self.buffer = self.buffer[match.end():]

                now = datetime.now()
                tag_name = f"{tag_type}:{tag_value}" if tag_value else tag_type
                self.tag_log.append((tag_type, tag_value, now))
                if self._csv_writer:
                    self._csv_writer.writerow([
                        now.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                        tag_name,
                    ])
                    self._log_file.flush()
                if self.director and tag_value:
                    self.director.execute_tag(tag_type, tag_value)
            elif match:
                output += self.buffer[: match.end()]
                self.buffer = self.buffer[match.end():]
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
        clean = re.sub(r"\[(\w+)(?::(\w+))?\]", self._flush_replace, remaining)
        return clean

    def _flush_replace(self, match: re.Match) -> str:
        if self._is_tag(match):
            return ""
        return match.group(0)

    def reset(self):
        self.buffer = ""
        self.tag_log = []

    def close(self):
        if self._log_file:
            self._log_file.close()
            self._log_file = None
