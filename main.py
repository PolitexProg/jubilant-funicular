import os
from pathlib import Path
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, ProgressBar, DirectoryTree, DataTable, Label, Input
from textual.containers import Vertical, Horizontal
from textual.binding import Binding
from textual import work
from mpv import MPV
from mpris_server.server import Server

SUPPORTED_EXTENSIONS = {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".opus"}

class HyprVibe(App):
    """Modern TUI Player for Hyprland/Arch. Optimized for Python 3.13"""

    CSS_PATH = "styles/style.tcss"

    BINDINGS = [
        Binding("space", "toggle_play", "Play/Pause"),
        Binding("s", "stop", "Stop"),
        Binding("n", "next_track", "Next"),
        Binding("p", "prev_track", "Prev"),
        Binding("f", "focus_search", "Search"),
        Binding("plus", "volume_up", "Vol +"),
        Binding("equal", "volume_up", "Vol +", show=False),
        Binding("minus", "volume_down", "Vol -"),
        Binding("q", "quit", "Quit"),
    ]

    def on_mount(self):
        # 1. Init MPV
        self.player = MPV(video=False, ytdl=True)
        self.player.volume = 100
        self.player.event_callback('end-file')(self.handle_end_file)

        # 2. Data
        self.all_tracks = []
        self.filtered_tracks = []
        self.current_index = -1

        # 3. UI setup
        table = self.query_one(DataTable)
        table.add_columns("№", "Название", "Формат")
        self.query_one("#vol-bar").progress = 100
        self.init_mpris()
        self.set_interval(0.1, self.update_ui)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="left-pane"):
                yield Label(" 📁 Explorer", classes="title")
                yield DirectoryTree("./", id="file-tree")

            with Vertical(id="right-pane"):
                yield Input(placeholder="🔍 Search Music (F)...", id="search-box")
                with Static(id="track-info"):
                    yield Label("Choice waiting...", id="track-name")

                yield DataTable(id="playlist", cursor_type="row")

                with Vertical(id="status-bar"):
                    yield ProgressBar(id="pbar", show_eta=False, show_percentage=False)
                    with Horizontal(id="controls-container"):
                        yield Label("00:00 / 00:00", id="time-label")
                        with Horizontal(id="volume-container"):
                            yield Label("Vol: ")
                            yield ProgressBar(id="vol-bar", total=130, show_eta=False, show_percentage=False)
                            yield Label("100%", id="vol-label")
        yield Footer()

    # --- MPRIS Logic (Python 3.13 Threading) ---

    @work(thread=True)
    def init_mpris(self):
        """Init MPRIS server in other thread."""
        try:
            self.mpris = Server("HyprVibe", adapter=None)
            # В mpris-server loop() обычно блокирующая функция
            self.mpris.loop()
        except Exception as e:
            self.call_from_thread(self.notify, f"MPRIS Error: {e}", severity="error")

    def update_mpris_status(self, path=None):
        """Update MPRIS metadata and playback status."""
        if hasattr(self, 'mpris'):
            if path:
                self.mpris.title = path.name
            self.mpris.playback_status = "Paused" if self.player.pause else "Playing"

    # --- Search Logic (Performance Worker) ---

    @work(thread=True)
    def filter_playlist(self, search_term: str):
        """Filter playlist based on search term in other thread."""
        filtered = [t for t in self.all_tracks if search_term in t.name.lower()]
        self.call_from_thread(self.sync_table, filtered)

    def sync_table(self, filtered_data):
        self.filtered_tracks = filtered_data
        table = self.query_one(DataTable)
        table.clear()
        for i, path in enumerate(self.filtered_tracks):
            table.add_row(str(i + 1), path.name, path.suffix.upper(), key=str(i))

    def on_input_changed(self, event: Input.Changed) -> None:
        self.filter_playlist(event.value.lower())

    # --- Playback Logic ---

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected):
        path = event.path
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            folder = path.parent
            self.all_tracks = sorted([f for f in folder.iterdir() if f.suffix.lower() in SUPPORTED_EXTENSIONS])
            self.query_one("#search-box").value = ""
            self.filter_playlist("")
            self.current_index = self.all_tracks.index(path)
            self.play_current_track()

    def play_current_track(self):
        if 0 <= self.current_index < len(self.filtered_tracks):
            track_path = self.filtered_tracks[self.current_index]
            self.player.play(str(track_path))
            self.query_one("#track-name").update(f"🎶 {track_path.name}")
            self.query_one(DataTable).move_cursor(row=self.current_index)
            self.update_mpris_status(track_path)

    def action_toggle_play(self):
        if self.player.filename:
            self.player.pause = not self.player.pause
            self.update_mpris_status()
            status = "⏸ Pause" if self.player.pause else "▶ Playing"
            self.query_one("#track-name").update(f"{status}: {Path(self.player.filename).name}")

    def action_stop(self):
        self.player.stop()
        if hasattr(self, 'mpris'): self.mpris.playback_status = "Stopped"
        self.query_one("#track-name").update("⏹ Stopped")
        self.query_one("#pbar").progress = 0

    # --- Volume Controls ---

    def action_volume_up(self):
        self.player.volume = min(self.player.volume + 5, 130)
        self.update_vol_ui()

    def action_volume_down(self):
        self.player.volume = max(self.player.volume - 5, 0)
        self.update_vol_ui()

    def update_vol_ui(self):
        v = int(self.player.volume)
        self.query_one("#vol-bar").progress = v
        self.query_one("#vol-label").update(f"{v}%")

    # --- UI Helpers ---

    def update_ui(self):
        try:
            pos = self.player.time_pos
            dur = self.player.duration
            if pos is not None and dur and dur > 0:
                self.query_one("#pbar").progress = (pos / dur) * 100
                t_str = f"{int(pos)//60:02}:{int(pos)%60:02} / {int(dur)//60:02}:{int(dur)%60:02}"
                self.query_one("#time-label").update(t_str)
        except: pass

    def action_next_track(self):
        if self.current_index < len(self.filtered_tracks) - 1:
            self.current_index += 1
            self.play_current_track()

    def handle_end_file(self, event):
        self.call_from_thread(self.action_next_track)

    def action_focus_search(self):
        self.query_one("#search-box").focus()

    def on_data_table_row_selected(self, event: DataTable.RowSelected):
        self.current_index = event.cursor_row
        self.play_current_track()

if __name__ == "__main__":
    HyprVibe().run()
