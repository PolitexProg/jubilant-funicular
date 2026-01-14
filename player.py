import mpv

class AudioPlayer:
    def __init__(self, error_callback, end_file_callback):
        self.client = mpv.MPV(video=False, ytdl=True)
        self.client.event_callback('end-file')(end_file_callback)

    def play(self, file_path: str):
        self.client.play(file_path)

    def toggle_pause(self):
        self.client.pause = not self.client.pause

    @property
    def position(self):
        return self.client.time_pos or 0

    @property
    def duration(self):
        return self.client.duration or 1

    @property
    def metadata(self):
        return self.client.metadata
