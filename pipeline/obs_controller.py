"""
OBS WebSocket controller for POSSESSION.

Controls scene switching and recording via OBS Studio's WebSocket API.
The AI embeds director tags in its generation; this module executes them.
"""

import obsws_python as obs


class OBSDirector:

    def __init__(self, host="localhost", port=4455, password=""):
        self.host = host
        self.port = port
        self.password = password
        self.client = None
        self.connected = False
        self.scene_map = {
            "wide": "Wide",
            "collar": "Collar",
            "hands": "Hands",
        }

    def connect(self):
        try:
            self.client = obs.ReqClient(
                host=self.host, port=self.port, password=self.password
            )
            self.connected = True
            scenes = self.client.get_scene_list()
            scene_names = [s["sceneName"] for s in scenes.scenes]
            return True, scene_names
        except Exception as e:
            self.connected = False
            return False, str(e)

    def disconnect(self):
        if self.client:
            self.client = None
            self.connected = False

    def switch_scene(self, key: str):
        if not self.connected:
            return
        scene_name = self.scene_map.get(key, key)
        try:
            self.client.set_current_program_scene(scene_name)
        except Exception as e:
            print(f"  [director] scene switch failed: {e}")

    def start_recording(self):
        if not self.connected:
            return
        try:
            self.client.start_record()
        except Exception as e:
            print(f"  [director] start recording failed: {e}")

    def stop_recording(self):
        if not self.connected:
            return
        try:
            self.client.stop_record()
        except Exception as e:
            print(f"  [director] stop recording failed: {e}")

    def execute_tag(self, tag_type: str, tag_value: str):
        if tag_type == "scene":
            self.switch_scene(tag_value)
        elif tag_type == "record":
            if tag_value == "start":
                self.start_recording()
            elif tag_value == "stop":
                self.stop_recording()
