"""
FocusForge — GoatGPT Edition (Splitter + No-Truncation)
-----------------------------------------------------------------
- Writing UI:
  • Modern dark theme, fullscreen (F11), zoom (Ctrl+= / Ctrl+- / Ctrl+0)
  • Editor + Collapsible **Sidebar** (Ctrl+Shift+P), now **mouse-resizable** via QSplitter
- Sidebar (Top→Bottom):
  • Progress & Stats (word count, WPM, timer arc, Idle Nuke lights)
  • Writing Partner (Inspire, Nudge, **Thesaurus for selection** on full-width row)
  • Goals • History • Notes • Moodboard (ambient animated panel)
- Focus features:
  • Idle Nuke: 2× speed visual-yet-minimal (green→yellow→**red** lit), ticks in final red grace
  • Write-or-Die: big on-theme countdown banner with pulsing **PANIC SAVE**; then purge
- Settings (Ctrl+,):
  • Appearance: Sidebar width, Button/Sidebar scale, Theme density
  • Audio: Enable ticks, Tick volume, Tick pitch
  • Behavior: WOD grace seconds, Auto-save during WOD, Idle Nuke timings, Speed multiplier
- Saves autosaves to ~/Documents/FocusForge/sessions and persists simple stats/settings.

Build:
  pip install PySide6 pyinstaller
  python focusforge.py
  pyinstaller --noconfirm --windowed --name FocusForge focusforge.py
"""

from __future__ import annotations
import sys, time, math, wave, struct, tempfile, json, re
from dataclasses import dataclass
from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtMultimedia import QSoundEffect

APP_NAME = "FocusForge"
APP_DIR = Path.home() / "Documents" / APP_NAME
AUTO_SAVE_DIR = APP_DIR / "sessions"
STATE_FILE = APP_DIR / "state.json"
SCRATCH_FILE = APP_DIR / "scratchpad.txt"
for p in [AUTO_SAVE_DIR]:
    p.mkdir(parents=True, exist_ok=True)

# ---------------- Defaults & Toggles (overridable in Settings) ----------------
DEFAULTS = {
    "sidebar_width": 480,         # wider by default; no truncation
    "button_scale": 1.0,          # scales sidebar button heights
    "theme_density": 1.0,         # 0.9 tighter, 1.1 roomier
    "ticks_enabled": True,
    "tick_volume": 0.35,
    "tick_freq": 1000,            # Hz
    "wod_grace_seconds": 3,
    "autosave_during_wod": False,
    "idle_warning_seconds": 20,
    "idle_red_grace_seconds": 5,
    "idle_nuke_trigger": 45,
    "speed_multiplier": 2.0,      # 2× faster Idle Nuke countdown
}

MOODBOARD_TIMER_MS = 80

# ---------------- Partner Packs ----------------
THESAURUS = {
    "good":["great","solid","compelling","effective","notable","admirable","strong","convincing","stellar","first-rate","noteworthy"],
    "bad":["weak","flat","unconvincing","inert","shaky","flimsy","tepid","lackluster","feeble","poor","subpar"],
    "very":["deeply","truly","remarkably","highly","distinctly","especially","exceptionally","profoundly","extraordinarily"],
    "said":["noted","added","replied","murmured","insisted","observed","remarked","whispered","muttered","admitted","explained"],
    "big":["vast","sizable","sweeping","expansive","considerable","immense","hefty","massive","enormous","colossal"],
    "small":["slight","modest","narrow","compact","minute","petite","skimpy","tiny","diminutive","miniature"],
    "fast":["swift","rapid","brisk","fleet","nimble","speedy","hasty","quick","snappy"],
    "slow":["leisurely","gradual","sluggish","languid","unhurried","plodding","deliberate"],
    "walk":["stroll","stride","amble","trudge","prowl","wander","saunter","shuffle","march"],
    "run":["sprint","dash","bolt","race","hurtle","scamper"],
    "look":["glance","peer","gaze","study","scan","regard","observe","notice","inspect"],
    "think":["consider","ponder","mull","weigh","reckon","reflect","contemplate"],
    "feel":["sense","perceive","register","suspect","ache","experience","endure"],
    "happy":["glad","pleased","delighted","elated","buoyant","cheerful","content"],
    "sad":["downcast","gloomy","sorrowful","despondent","melancholy","forlorn"],
    "angry":["irritated","annoyed","furious","livid","incensed","seething"],
    "afraid":["scared","fearful","anxious","uneasy","terrified","petrified"],
    "beautiful":["stunning","gorgeous","elegant","graceful","striking","radiant"],
    "ugly":["unsightly","hideous","grotesque","unattractive","harsh"],
    "interesting":["intriguing","absorbing","compelling","engaging","captivating"],
    "boring":["dull","tedious","monotonous","stale","lifeless"],
    "quickly":["swiftly","rapidly","promptly","briskly","in a flash"],
    "slowly":["gradually","leisurely","unhurriedly","at a crawl"],
    "important":["crucial","vital","essential","pivotal","significant","central"],
    "necessary":["required","needed","indispensable","obligatory","mandatory"],
    "show":["reveal","display","exhibit","demonstrate","unveil"],
    "tell":["say","state","declare","relate","recount","narrate"],
    "move":["shift","stir","budge","relocate","advance","proceed"],
    "go":["leave","depart","head","proceed","venture"],
    "come":["arrive","approach","turn up","appear"],
    "get":["obtain","receive","acquire","secure","gain"],
    "make":["create","produce","craft","forge","assemble","compose"],
    "use":["employ","utilize","apply","leverage"],
    "find":["discover","locate","unearth","identify"],
    "hear":["detect","catch","overhear","listen to"],
    "see":["notice","spot","witness","discern","behold"],
    "loud":["booming","thunderous","clamorous","blaring","raucous"],
    "quiet":["hushed","muted","soft","subdued","whisper-soft"],
    "cold":["chilly","frigid","icy","gelid","brisk"],
    "hot":["warm","toasty","sweltering","scorching","sultry"],
    "light":["faint","dim","pale","soft","lambent"],
    "dark":["dusky","murky","inky","obsidian","nocturnal"],
}
PROMPTS = [
    "Write one paragraph that ends with an unexpected question.",
    "Describe a room using only sounds and textures—no colors.",
    "Let two characters disagree politely, but reveal a secret in the subtext.",
    "Start a scene with: ‘I almost told the truth.’",
    "Explain a complex emotion without naming it.",
    "Write a single sentence of exactly 30 words.",
    "Introduce a place as if it’s a character with motives.",
    "Give an ordinary object a monologue.",
    "Write the opening to a letter you’ll never send.",
    "Rewrite your last paragraph in present tense.",
    "Describe weather without naming the weather.",
    "Draft a scene that hides the key fact until the last line.",
    "A character avoids a phone call. Why?",
    "Write a micro-essay titled ‘On Waiting’.",
    "Open with the line: ‘We agreed not to talk about it.’",
    "Write a scene with two characters who both think they’re right.",
    "Describe a smell that unlocks a memory you didn’t know you had.",
    "Let the setting escalate the conflict.",
    "Rewrite a paragraph removing every adjective; add power nouns and verbs.",
    "Write a scene where the lie sounds kinder than the truth.",
    "Summarize your story as a movie trailer voiceover.",
    "Give your antagonist one defensible point.",
    "Describe a hand doing something revealing.",
    "Write a scene backward—start at the end and step in reverse.",
    "Two texts, same minute, opposite news. Show the moment.",
    "Describe a crowd without counting anyone.",
    "Something precious is lost in a very ordinary way.",
    "Write a one-page story without using ‘was’ or ‘were’.",
    "Your character hears a song from childhood; show what it does to them.",
]
NUDGES = [
    "Zoom in on one sensory detail and linger for three sentences.",
    "Cut the weakest adverb in your last paragraph.",
    "Swap one cliché for a fresher image.",
    "Change one line of dialogue to subtext.",
    "What changes if you raise the stakes by 10%?",
    "Name the want vs. the need of your protagonist in a sentence.",
    "Replace a generic noun with a concrete one.",
    "Shorten one long sentence; lengthen one short one.",
    "Swap passive voice to active in one sentence.",
    "Give someone a tiny contradiction (a neat mess, a kind insult).",
    "Turn a ‘telling’ sentence into an image a camera could capture.",
    "Strike one sentence you like but don’t need.",
    "Make the last word of your paragraph a verb.",
    "Give every paragraph a ‘job’; cut the one without a job.",
    "Insert a 5-word sentence to change rhythm.",
    "Merge two flat sentences into one with cause→effect.",
    "Swap one dialogue tag for an action beat.",
    "Replace one abstract emotion with a physical cue.",
    "Introduce a micro-ticking-clock inside the larger scene.",
    "Raise or lower formality of your diction by one notch and see what breaks.",
]

# ---------------- Beeper with device fallback ----------------
class Beeper(QtCore.QObject):
    """Generate a tiny WAV and play via QSoundEffect. Falls back if device dislikes a format."""
    def __init__(self, parent=None, freq=1000, ms=60, volume=0.35, enabled=True):
        super().__init__(parent)
        self.enabled = enabled
        self.fx = QSoundEffect(self)
        self.set_params(freq, ms, volume)

    def set_params(self, freq, ms, volume):
        self.freq, self.ms = int(freq), int(ms)
        self.fx.setVolume(max(0.0, min(1.0, float(volume))))
        self._select_working_wav()

    def _select_working_wav(self):
        for sr in (48000, 44100, 22050):  # avoid QAudioFormat not supported
            path = self._ensure_wav(sr)
            url = QtCore.QUrl.fromLocalFile(path)
            self.fx.setSource(url)
            self._current_url = url
            self._current_sr = sr
            return
        self.enabled = False

    def _ensure_wav(self, sr):
        tmpdir = Path(tempfile.gettempdir()) / APP_NAME
        tmpdir.mkdir(exist_ok=True)
        path = tmpdir / f"tick_{self.freq}Hz_{self.ms}ms_{sr}sr.wav"
        if path.exists(): return str(path)
        frames = int(sr * self.ms / 1000)
        with wave.open(str(path), "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            for i in range(frames):
                t = i / sr
                env = 0.5*(1-math.cos(2*math.pi*min(1, i/frames)))  # Hann envelope
                s = int(env * 32767 * math.sin(2*math.pi*self.freq*t))
                w.writeframes(struct.pack("<h", s))
        return str(path)

    def tick(self):
        if not self.enabled: return
        self.fx.stop(); self.fx.setSource(self._current_url); self.fx.play()

# ---------------- UI Bits (Stoplight, Arc, Mood) ----------------
class StoplightWidget(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(114, 34)
        self.phase = 'off'; self.progress = 0.0
        self._pulse = 0.0
        self._anim = QtCore.QPropertyAnimation(self, b"pulse")
        self._anim.setStartValue(0.0); self._anim.setEndValue(1.0)
        self._anim.setDuration(900); self._anim.setLoopCount(-1)

    def get_pulse(self): return self._pulse
    def set_pulse(self, v: float): self._pulse = v; self.update()
    pulse = QtCore.Property(float, get_pulse, set_pulse)

    def set_state(self, phase: str, progress: float = 0.0):
        if self.phase != phase:
            if phase == 'red': self._anim.start()
            else: self._anim.stop()
        self.phase = phase
        self.progress = max(0.0, min(1.0, progress))
        self.update()

    def paintEvent(self, ev):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = 18; pad = 12; h = self.height()
        centers = [QtCore.QPointF(pad + r/2, h/2),
                   QtCore.QPointF(pad*2 + 3*r/2, h/2),
                   QtCore.QPointF(pad*3 + 5*r/2, h/2)]
        colors = {'green': QtGui.QColor('#2ecc71'),
                  'yellow': QtGui.QColor('#f1c40f'),
                  'red': QtGui.QColor('#ff4d4f'),
                  'off': QtGui.QColor('#353535')}
        phases = ['green','yellow','red']
        active = {'green': False, 'yellow': False, 'red': False}
        if self.phase in active:
            idx = phases.index(self.phase)
            for i in range(idx+1): active[phases[i]] = True

        for i, name in enumerate(phases):
            c = centers[i]; rect = QtCore.QRectF(c.x()-r/2, c.y()-r/2, r, r)
            fill = colors[name] if active[name] else colors['off']
            if active[name]:
                glow = QtGui.QColor(fill); glow.setAlpha(70 if name!='red' else 140)
                p.setPen(QtCore.Qt.NoPen); p.setBrush(glow)
                p.drawEllipse(rect.adjusted(-3, -3, 3, 3))
            p.setPen(QtGui.QPen(QtGui.QColor('#1e1e1e'), 1)); p.setBrush(fill); p.drawEllipse(rect)

        if self.phase in ('yellow','red'):
            idx = 1 if self.phase=='yellow' else 2
            c = centers[idx]; rr = r + 8
            rect = QtCore.QRectF(c.x()-rr/2, c.y()-rr/2, rr, rr)
            col = colors[self.phase]
            p.setPen(QtGui.QPen(col, 3))
            span = int(360 * (1.0 - self.progress))
            p.drawArc(rect, 90*16, -span*16)
        p.end()

class ProgressArc(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedSize(84, 84); self.progress = 0.0
    def set_progress(self, v: float): self.progress = max(0.0, min(1.0, v)); self.update()
    def paintEvent(self, e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = min(self.width(), self.height()) - 6
        rect = QtCore.QRectF((self.width()-r)/2, (self.height()-r)/2, r, r)
        p.setPen(QtGui.QPen(QtGui.QColor("#2a2a2a"), 5)); p.drawEllipse(rect)
        p.setPen(QtGui.QPen(QtGui.QColor("#6a8cff"), 5))
        span = int(360 * self.progress)
        p.drawArc(rect, 90*16, -span*16)
        p.end()

class AmbientMoodboard(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.phase = 0.0
        self.timer = QtCore.QTimer(self); self.timer.setInterval(MOODBOARD_TIMER_MS)
        self.timer.timeout.connect(self._tick); self.timer.start()
    def _tick(self): self.phase = (self.phase + 0.01) % 1.0; self.update()
    def paintEvent(self, e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.Antialiasing)
        g = QtGui.QRadialGradient(self.rect().center(), max(self.width(), self.height()))
        a = int(40 + 30*math.sin(2*math.pi*self.phase))
        b = int(40 + 30*math.sin(2*math.pi*(self.phase+0.33)))
        g.setColorAt(0.0, QtGui.QColor(60+a, 90+b, 255, 35))
        g.setColorAt(1.0, QtGui.QColor(0, 0, 0, 0))
        p.fillRect(self.rect(), g); p.end()

# ---------------- Session State ----------------
@dataclass
class SessionState:
    running: bool = False
    start_time: float = 0.0
    seconds_total: int = 0
    word_target: int = 0
    start_word_count: int = 0
    last_keypress_time: float = 0.0
    remaining_seconds: int = 0
    initialized: bool = False
    wod_warning_active: bool = False
    # NEW: baselines for "meaningful progress" (Idle Nuke reset)
    progress_word_baseline: int = 0
    progress_sentence_baseline: int = 0

# ---------------- Settings Dialog ----------------
class SettingsDialog(QtWidgets.QDialog):
    def __init__(self, parent, settings: dict):
        super().__init__(parent)
        self.setWindowTitle("Settings • FocusForge")
        self.setModal(True)
        self.settings = settings.copy()

        tabs = QtWidgets.QTabWidget()
        tabs.addTab(self._appearance_tab(), "Appearance")
        tabs.addTab(self._audio_tab(), "Audio")
        tabs.addTab(self._behavior_tab(), "Behavior")

        btns = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept); btns.rejected.connect(self.reject)

        v = QtWidgets.QVBoxLayout(self)
        v.addWidget(tabs); v.addWidget(btns)

    def _appearance_tab(self):
        w = QtWidgets.QWidget(); f = QtWidgets.QFormLayout(w)
        self.sb_width = QtWidgets.QSpinBox(); self.sb_width.setRange(320, 720); self.sb_width.setValue(self.settings["sidebar_width"])
        self.btn_scale = QtWidgets.QDoubleSpinBox(); self.btn_scale.setDecimals(2); self.btn_scale.setRange(0.8, 1.8); self.btn_scale.setSingleStep(0.05); self.btn_scale.setValue(self.settings["button_scale"])
        self.density = QtWidgets.QDoubleSpinBox(); self.density.setDecimals(2); self.density.setRange(0.85, 1.2); self.density.setSingleStep(0.05); self.density.setValue(self.settings["theme_density"])
        f.addRow("Sidebar width", self.sb_width)
        f.addRow("Button / Sidebar scale", self.btn_scale)
        f.addRow("Theme density", self.density)
        return w

    def _audio_tab(self):
        w = QtWidgets.QWidget(); f = QtWidgets.QFormLayout(w)
        self.enable_ticks = QtWidgets.QCheckBox(); self.enable_ticks.setChecked(self.settings["ticks_enabled"])
        self.tick_volume = QtWidgets.QSlider(QtCore.Qt.Horizontal); self.tick_volume.setRange(0, 100); self.tick_volume.setValue(int(self.settings["tick_volume"]*100))
        self.tick_freq = QtWidgets.QSpinBox(); self.tick_freq.setRange(200, 3000); self.tick_freq.setValue(self.settings["tick_freq"])
        f.addRow("Enable ticks", self.enable_ticks)
        f.addRow("Tick volume", self.tick_volume)
        f.addRow("Tick pitch (Hz)", self.tick_freq)
        return w

    def _behavior_tab(self):
        w = QtWidgets.QWidget(); f = QtWidgets.QFormLayout(w)
        self.wod_grace = QtWidgets.QSpinBox(); self.wod_grace.setRange(1, 10); self.wod_grace.setValue(self.settings["wod_grace_seconds"])
        self.autosave_wod = QtWidgets.QCheckBox(); self.autosave_wod.setChecked(self.settings["autosave_during_wod"])
        self.idle_warn = QtWidgets.QSpinBox(); self.idle_warn.setRange(5, 120); self.idle_warn.setValue(self.settings["idle_warning_seconds"])
        self.idle_red = QtWidgets.QSpinBox(); self.idle_red.setRange(2, 20); self.idle_red.setValue(self.settings["idle_red_grace_seconds"])
        self.idle_trigger = QtWidgets.QSpinBox(); self.idle_trigger.setRange(10, 300); self.idle_trigger.setValue(self.settings["idle_nuke_trigger"])
        self.speed_mult = QtWidgets.QDoubleSpinBox(); self.speed_mult.setDecimals(1); self.speed_mult.setRange(0.5, 5.0); self.speed_mult.setSingleStep(0.1); self.speed_mult.setValue(self.settings["speed_multiplier"])
        f.addRow("WOD grace seconds", self.wod_grace)
        f.addRow("Auto-save during WOD", self.autosave_wod)
        f.addRow("Idle warn (yellow) at", self.idle_warn)
        f.addRow("Idle RED grace (s)", self.idle_red)
        f.addRow("Idle purge at (s)", self.idle_trigger)
        f.addRow("Idle speed multiplier", self.speed_mult)
        return w

    def values(self):
        return {
            "sidebar_width": self.sb_width.value(),
            "button_scale": float(self.btn_scale.value()),
            "theme_density": float(self.density.value()),
            "ticks_enabled": self.enable_ticks.isChecked(),
            "tick_volume": self.tick_volume.value()/100.0,
            "tick_freq": self.tick_freq.value(),
            "wod_grace_seconds": self.wod_grace.value(),
            "autosave_during_wod": self.autosave_wod.isChecked(),
            "idle_warning_seconds": self.idle_warn.value(),
            "idle_red_grace_seconds": self.idle_red.value(),
            "idle_nuke_trigger": self.idle_trigger.value(),
            "speed_multiplier": float(self.speed_mult.value()),
        }

# ---------------- Main Window ----------------
class FocusForge(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowFlag(QtCore.Qt.FramelessWindowHint)
        self.resize(1220, 780)

        # Load settings/state
        self.settings = DEFAULTS.copy()
        self._today_words, self._streak_days, self._last_day = 0, 0, ""
        self._load_state()
        self._zoom = 1.0
        self._is_fullscreen = False
        self.sidebar_expanded = True

        # Audio beeper
        self.beeper = Beeper(self,
                             freq=self.settings["tick_freq"],
                             ms=60,
                             volume=self.settings["tick_volume"],
                             enabled=self.settings["ticks_enabled"])
        self._last_red_tick_index = -1

        self.state = SessionState()
        self.auto_save_timer = QtCore.QTimer(self); self.auto_save_timer.timeout.connect(self._auto_save)
        self.tick = QtCore.QTimer(self); self.tick.setInterval(250); self.tick.timeout.connect(self._on_tick)

        self._build_ui()
        self._apply_styles()
        self._apply_zoom()

        # shortcuts
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+S"), self, self._manual_save)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+N"), self, self._new_doc)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+I"), self, self._inspire)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+G"), self, self._nudge)
        QtGui.QShortcut(QtGui.QKeySequence("F11"), self, self.toggle_fullscreen)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+="), self, self.zoom_in)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl++"), self, self.zoom_in)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+-"), self, self.zoom_out)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+0"), self, self.zoom_reset)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+Shift+P"), self, self.toggle_sidebar)
        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+,"), self, self.open_settings)

    # --- Build UI ---
    def _build_ui(self):
        central = QtWidgets.QWidget(); self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central); root.setContentsMargins(0,0,0,0); root.setSpacing(0)

        # Title bar
        tb = QtWidgets.QWidget(); tb_l = QtWidgets.QHBoxLayout(tb); tb_l.setContentsMargins(10,6,10,6)
        self.title_lbl = QtWidgets.QLabel(APP_NAME); self.title_lbl.setStyleSheet("font-size:14px; font-weight:600; letter-spacing:0.5px;")
        tb_l.addWidget(self.title_lbl); tb_l.addStretch(1)
        self.sidebar_btn = QtWidgets.QPushButton("☰ Panel"); self.sidebar_btn.setToolTip("Toggle Sidebar (Ctrl+Shift+P)"); self.sidebar_btn.clicked.connect(self.toggle_sidebar)
        self.fs_btn = QtWidgets.QPushButton("⤢"); self.fs_btn.setToolTip("Full Screen (F11)"); self.fs_btn.clicked.connect(self.toggle_fullscreen)
        self.min_btn = QtWidgets.QPushButton("–"); self.min_btn.clicked.connect(self.showMinimized)
        self.close_btn = QtWidgets.QPushButton("×"); self.close_btn.clicked.connect(self.close)
        for b in [self.sidebar_btn, self.fs_btn, self.min_btn, self.close_btn]:
            b.setMinimumSize(32, 26)
        tb_l.addWidget(self.sidebar_btn); tb_l.addWidget(self.fs_btn); tb_l.addWidget(self.min_btn); tb_l.addWidget(self.close_btn)
        root.addWidget(tb)

        # Controls
        controls = QtWidgets.QWidget(); ch = QtWidgets.QHBoxLayout(controls); ch.setContentsMargins(14,10,14,10); ch.setSpacing(10)
        self.duration_spin = QtWidgets.QSpinBox(); self.duration_spin.setRange(1,180); self.duration_spin.setValue(25); self.duration_spin.setSuffix(" min")
        self.word_target_spin = QtWidgets.QSpinBox(); self.word_target_spin.setRange(0,20000); self.word_target_spin.setValue(0); self.word_target_spin.setPrefix("Target "); self.word_target_spin.setSuffix(" words")
        self.wod_toggle = QtWidgets.QCheckBox("Write-or-Die"); self.idle_nuke_toggle = QtWidgets.QCheckBox("Idle Nuke")
        self.start_btn = QtWidgets.QPushButton("Start"); self.pause_btn = QtWidgets.QPushButton("Pause"); self.reset_btn = QtWidgets.QPushButton("Reset")
        self.start_btn.clicked.connect(self.start_session); self.pause_btn.clicked.connect(self.pause_session); self.reset_btn.clicked.connect(self.reset_session)
        self.zoom_out_btn = QtWidgets.QPushButton("–"); self.zoom_out_btn.setToolTip("Zoom Out (Ctrl+-)"); self.zoom_out_btn.clicked.connect(self.zoom_out)
        self.zoom_in_btn  = QtWidgets.QPushButton("+"); self.zoom_in_btn.setToolTip("Zoom In (Ctrl+=)");  self.zoom_in_btn.clicked.connect(self.zoom_in)
        ch.addWidget(self.duration_spin); ch.addWidget(self.word_target_spin); ch.addWidget(self.wod_toggle); ch.addWidget(self.idle_nuke_toggle)
        ch.addStretch(1); ch.addWidget(self.zoom_out_btn); ch.addWidget(self.zoom_in_btn); ch.addWidget(self.start_btn); ch.addWidget(self.pause_btn); ch.addWidget(self.reset_btn)
        root.addWidget(controls)

        # --- Split area (QSplitter for draggable resize) ---
        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.splitter.setHandleWidth(6)
        self.splitter.setChildrenCollapsible(False)

        # Editor
        self.editor = QtWidgets.QPlainTextEdit()
        self.editor.setPlaceholderText("Write here. Ctrl+S to save, Ctrl+I for a prompt, Ctrl+G for a nudge.")
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.installEventFilter(self)

        # Sidebar container
        self.sidebar = QtWidgets.QWidget()
        self.sidebar.setMinimumWidth(0)  # collapsible to 0 via splitter
        sb = QtWidgets.QVBoxLayout(self.sidebar); sb.setContentsMargins(12,12,12,12); sb.setSpacing(12)

        # --- Top: Stats card ---
        stats_card = QtWidgets.QGroupBox("Progress & Stats")
        sl = QtWidgets.QGridLayout(stats_card); sl.setContentsMargins(10,10,10,10); sl.setHorizontalSpacing(12); sl.setVerticalSpacing(8)
        self.arc = ProgressArc(); self.stoplight = StoplightWidget()
        self.words_lbl = QtWidgets.QLabel("0 words"); self.wpm_lbl = QtWidgets.QLabel("0 wpm"); self.clock_lbl = QtWidgets.QLabel("00:00"); self.mode_lbl  = QtWidgets.QLabel("Idle")
        sl.addWidget(self.arc, 0,0,2,1); sl.addWidget(self.stoplight, 0,1,1,2)
        sl.addWidget(self.clock_lbl, 1,1); sl.addWidget(self.wpm_lbl, 1,2); sl.addWidget(self.words_lbl, 2,0,1,3); sl.addWidget(self.mode_lbl, 3,0,1,3)
        sb.addWidget(stats_card)

        # --- Middle: Writing Partner (grid; Thesaurus full-width row) ---
        partner_card = QtWidgets.QGroupBox("Writing Partner")
        pl = QtWidgets.QVBoxLayout(partner_card); pl.setContentsMargins(10,10,10,10); pl.setSpacing(10)
        self.prompt_box = QtWidgets.QTextEdit(); self.prompt_box.setReadOnly(True); self.prompt_box.setFixedHeight(120)

        btn_grid = QtWidgets.QGridLayout(); btn_grid.setHorizontalSpacing(10); btn_grid.setVerticalSpacing(10)
        inspire_btn = QtWidgets.QPushButton("Inspire ✨ (Ctrl+I)")
        nudge_btn   = QtWidgets.QPushButton("Nudge ➜ (Ctrl+G)")
        thes_btn    = QtWidgets.QPushButton("Thesaurus for selection")
        for b in (inspire_btn, nudge_btn, thes_btn):
            b.setMinimumHeight(int(34 * self.settings["button_scale"]))
            b.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        btn_grid.addWidget(inspire_btn, 0, 0)
        btn_grid.addWidget(nudge_btn,   0, 1)
        btn_grid.addWidget(thes_btn,    1, 0, 1, 2)
        inspire_btn.clicked.connect(self._inspire); nudge_btn.clicked.connect(self._nudge); thes_btn.clicked.connect(self._thesaurus)

        pl.addWidget(self.prompt_box)
        pl.addLayout(btn_grid)
        sb.addWidget(partner_card)

        # --- Bottom: Goals/History/Scratch/Mood ---
        tools_card = QtWidgets.QGroupBox("Goals • History • Notes • Mood")
        tl = QtWidgets.QGridLayout(tools_card); tl.setContentsMargins(10,10,10,10); tl.setHorizontalSpacing(10); tl.setVerticalSpacing(8)
        tl.addWidget(QtWidgets.QLabel("Word Goal"), 0,0)
        self.goal_words_bar = QtWidgets.QProgressBar(); self.goal_words_bar.setRange(0,100); self.goal_words_bar.setValue(0); tl.addWidget(self.goal_words_bar, 0,1,1,2)
        tl.addWidget(QtWidgets.QLabel("Time Goal"), 1,0)
        self.goal_time_bar = QtWidgets.QProgressBar(); self.goal_time_bar.setRange(0,100); self.goal_time_bar.setValue(0); tl.addWidget(self.goal_time_bar, 1,1,1,2)
        self.today_words_lbl = QtWidgets.QLabel("Today: 0 words"); self.streak_lbl = QtWidgets.QLabel("Streak: 0 days"); self.badges_lbl = QtWidgets.QLabel("Badges: —")
        tl.addWidget(self.today_words_lbl, 2,0,1,3); tl.addWidget(self.streak_lbl, 3,0,1,3); tl.addWidget(self.badges_lbl, 4,0,1,3)
        tl.addWidget(QtWidgets.QLabel("Scratchpad (not in word count)"), 5,0,1,3)
        self.scratch = QtWidgets.QTextEdit(); self.scratch.setFixedHeight(90); self.scratch.textChanged.connect(self._save_scratchpad)
        tl.addWidget(self.scratch, 6,0,1,3)
        self.mood = AmbientMoodboard(); self.mood.setMinimumHeight(60); tl.addWidget(self.mood, 7,0,1,3)
        sb.addWidget(tools_card, 1)

        # Put widgets into splitter
        self.splitter.addWidget(self.editor)
        self.splitter.addWidget(self.sidebar)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        root.addWidget(self.splitter, 1)

        # Initial sizes (use saved width if available)
        initial_sidebar = int(self.settings.get("sidebar_width", DEFAULTS["sidebar_width"]))
        self.splitter.setSizes([max(1, self.width() - initial_sidebar), initial_sidebar])

        # Remember width when user drags the handle
        def _remember_width(pos, index):
            sizes = self.splitter.sizes()
            self.settings["sidebar_width"] = max(0, sizes[1])
            self._save_state()
        self.splitter.splitterMoved.connect(_remember_width)

        # WOD banner overlay
        self.banner = QtWidgets.QWidget(self); self.banner.setVisible(False); self.banner.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        bl = QtWidgets.QHBoxLayout(self.banner); bl.setContentsMargins(16,12,16,12)
        self.banner_label = QtWidgets.QLabel(""); self.banner_label.setAlignment(QtCore.Qt.AlignCenter)
        self.banner_panic = QtWidgets.QPushButton("PANIC SAVE")
        bl.addWidget(self.banner_label, stretch=1); bl.addWidget(self.banner_panic)
        self.banner.setStyleSheet("""
            QWidget#Banner { background: rgba(255,77,79,0.94); border-radius: 12px; border:1px solid rgba(0,0,0,0.35); }
            QLabel { color:#fff; font-weight:800; }
            QPushButton { color:#fff; font-weight:800; padding:10px 16px; border-radius:10px; background:rgba(0,0,0,0.25); border:1px solid rgba(255,255,255,0.35); }
            QPushButton:hover { background:rgba(0,0,0,0.35); }
            QPushButton:pressed { background:rgba(0,0,0,0.5); }
        """)
        self.banner.setObjectName("Banner")
        self.banner_effect = QtWidgets.QGraphicsOpacityEffect(self.banner_panic); self.banner_panic.setGraphicsEffect(self.banner_effect)
        self.banner_anim = QtCore.QPropertyAnimation(self.banner_effect, b"opacity", self); self.banner_anim.setDuration(500); self.banner_anim.setStartValue(0.35); self.banner_anim.setEndValue(1.0); self.banner_anim.setLoopCount(-1); self.banner_anim.setEasingCurve(QtCore.QEasingCurve.InOutSine)
        self.banner_panic.clicked.connect(self._panic_save)

    # --- Styling (no unsupported box-shadow) ---
    def _apply_styles(self):
        density = float(self.settings["theme_density"])
        pad = int(14 * density)
        self.setStyleSheet(f"""
            QWidget {{ background:#121212; color:#e9e9e9; font-family:Inter, Segoe UI, 'SF Pro Display', Arial; }}
            QPlainTextEdit, QTextEdit {{
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0f0f0f, stop:1 #0a0a0a);
                border:1px solid #2a2a2a; border-radius:12px; padding:{pad}px; font-size:{int(15*self._zoom)}px; line-height:1.55;
            }}
            QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QLabel {{ font-size:{int(13*self._zoom)}px; }}
            QGroupBox {{ border:1px solid #262626; border-radius:12px; margin-top:8px; }}
            QGroupBox::title {{ subcontrol-origin: margin; left:10px; padding:0 4px; color:#9db2ff; }}
            QPushButton {{ background:#1b1b1b; border:1px solid #2f2f2f; border-radius:10px; padding:8px 12px; }}
            QPushButton:hover {{ background:#262626; }}
            QPushButton:pressed {{ background:#2e2e2e; }}
            QProgressBar {{ background:#0f0f0f; border:1px solid #2a2a2a; border-radius:8px; height:10px; text-visible:false; }}
            QProgressBar::chunk {{ background:#6a8cff; border-radius:8px; }}
            QToolTip {{ background:#222; color:#eee; border:1px solid #444; }}
        """)
        # make the splitter handle subtly visible
        self.splitter.setStyleSheet("""
            QSplitter::handle { background:#1a1a1a; }
            QSplitter::handle:horizontal { width:6px; }
        """)

    # --- Zoom & Fullscreen ---
    def _apply_zoom(self):
        f = self.editor.font(); f.setPointSizeF(14*self._zoom); self.editor.setFont(f)

    def zoom_in(self):   self._zoom = min(1.8, self._zoom + 0.1); self._apply_styles(); self._apply_zoom()
    def zoom_out(self):  self._zoom = max(0.7, self._zoom - 0.1); self._apply_styles(); self._apply_zoom()
    def zoom_reset(self):self._zoom = 1.0; self._apply_styles(); self._apply_zoom()

    def toggle_fullscreen(self):
        if getattr(self, "_is_fullscreen", False): self.showNormal(); self._is_fullscreen = False
        else: self.showFullScreen(); self._is_fullscreen = True

    # --- Sidebar toggle (works with splitter) ---
    def toggle_sidebar(self):
        sizes = self.splitter.sizes()
        total = sum(sizes) if sum(sizes) > 0 else max(1, self.width())
        if sizes[1] > 0:
            # collapse: remember width, then hide
            self.settings["sidebar_width"] = sizes[1]
            self._save_state()
            self.splitter.setSizes([total, 0])
            self.sidebar_expanded = False
        else:
            # expand: restore last width (fallback to setting or default)
            w = int(self.settings.get("sidebar_width", DEFAULTS["sidebar_width"]))
            w = max(320, min(w, int(total * 0.6)))
            self.splitter.setSizes([max(1, total - w), w])
            self.sidebar_expanded = True

    # --- Layout / Overlay ---
    def resizeEvent(self, e: QtGui.QResizeEvent):
        super().resizeEvent(e)
        if self.banner.isVisible(): self._position_banner()

    def _position_banner(self):
        g = self.centralWidget().geometry()
        w = min(self.width() * 0.9, 760)
        self.banner.setFixedWidth(int(w)); self.banner.adjustSize()
        bx = g.x() + (g.width() - self.banner.width()) // 2; by = g.y() + 12
        self.banner.move(bx, by)

    # --- Settings handling ---
    def open_settings(self):
        dlg = SettingsDialog(self, self.settings)
        if dlg.exec() == QtWidgets.QDialog.Accepted:
            self.settings.update(dlg.values())
            # Apply live changes
            self._apply_styles()
            # Update splitter sizes to new sidebar width
            total = max(1, sum(self.splitter.sizes())) or self.width()
            w = int(self.settings["sidebar_width"])
            self.splitter.setSizes([max(1, total - w), w])
            # Update partner button heights
            for btn in self.findChildren(QtWidgets.QPushButton):
                if btn.text().startswith(("Inspire", "Nudge", "Thesaurus")):
                    btn.setMinimumHeight(int(34 * self.settings["button_scale"]))
            # Audio changes
            self.beeper.enabled = self.settings["ticks_enabled"]
            self.beeper.set_params(self.settings["tick_freq"], 60, self.settings["tick_volume"])
            self._save_state()

    # --- State persistence ---
    def _load_state(self):
        if STATE_FILE.exists():
            try:
                s = json.loads(STATE_FILE.read_text())
                if "settings" in s:
                    self.settings.update({k: s["settings"].get(k, v) for k, v in DEFAULTS.items()})
                self._today_words = int(s.get("today_words", 0))
                self._streak_days = int(s.get("streak_days", 0))
                self._last_day = s.get("last_day", "")
            except Exception:
                pass

    def _save_state(self):
        today = time.strftime("%Y-%m-%d")
        if self._last_day != today:
            if self._last_day:
                prev = time.strptime(self._last_day, "%Y-%m-%d")
                today_t = time.strptime(today, "%Y-%m-%d")
                if (time.mktime(today_t) - time.mktime(prev)) <= 60*60*24*1.5:
                    self._streak_days += 1
                else:
                    self._streak_days = 1
            else:
                self._streak_days = 1
            self._today_words = 0
            self._last_day = today

        data = {
            "settings": self.settings,
            "today_words": self._today_words,
            "streak_days": self._streak_days,
            "last_day": self._last_day,
        }
        try:
            STATE_FILE.write_text(json.dumps(data))
        except Exception:
            pass

    def _update_history_labels(self):
        self.today_words_lbl.setText(f"Today: {self._today_words} words")
        self.streak_lbl.setText(f"Streak: {self._streak_days} days")
        badges = []
        if self._today_words >= 500: badges.append("500+ in a day")
        if self.state.seconds_total >= 60*60: badges.append("60-min session")
        self.badges_lbl.setText("Badges: " + (", ".join(badges) if badges else "—"))

    # --- Scratchpad ---
    def _save_scratchpad(self):
        try:
            SCRATCH_FILE.write_text(self.scratch.toPlainText(), encoding="utf-8")
        except Exception:
            pass

    # --- Session Control ---
    def start_session(self):
        if self.state.running: return
        now = time.time()
        if not self.state.initialized:
            self.state.seconds_total = self.duration_spin.value() * 60
            self.state.remaining_seconds = self.state.seconds_total
            self.state.word_target = self.word_target_spin.value()
            self.state.start_word_count = self._word_count()
            self.state.initialized = True
            self._save_state()
        self.state.start_time = now
        self.state.last_keypress_time = now
        # NEW: initialize baselines at session start
        self.state.progress_word_baseline = self._word_count()
        self.state.progress_sentence_baseline = self._sentence_count()

        self.state.running = True; self.tick.start()
        if self.settings["autosave_during_wod"] or not self.wod_toggle.isChecked():
            self.auto_save_timer.start(30_000)
        else:
            self.auto_save_timer.stop()
        self.mode_lbl.setText("FOCUS")

    def pause_session(self):
        if not self.state.running: return
        elapsed = int(time.time() - self.state.start_time)
        self.state.remaining_seconds = max(0, self.state.seconds_total - elapsed)
        self.state.seconds_total = self.state.remaining_seconds
        self.state.running = False; self.tick.stop(); self.auto_save_timer.stop()
        self.mode_lbl.setText("Paused")
        self.stoplight.set_state('off', 0.0)

    def reset_session(self):
        self.pause_session()
        self.state.initialized = False
        self.state.seconds_total = 0
        self.state.remaining_seconds = 0
        self.state.wod_warning_active = False
        self.clock_lbl.setText(self._fmt_time(self.duration_spin.value()*60))
        self.stoplight.set_state('off', 0.0)
        self.banner.hide(); self.banner_anim.stop()

    # --- Timer Tick ---
    def _on_tick(self):
        if not self.state.running: return

        elapsed = int(time.time() - self.state.start_time)
        remaining = max(0, self.state.seconds_total - elapsed)
        self.state.remaining_seconds = remaining
        total = max(1, self.duration_spin.value()*60)

        # Stats
        self.clock_lbl.setText(self._fmt_time(remaining))
        self.arc.set_progress((total - remaining) / float(total))

        words_now = self._word_count()
        self.words_lbl.setText(f"{words_now} words")
        mins = max(0.25, (time.time() - self.state.start_time)/60.0)
        wpm = int((words_now - self.state.start_word_count) / mins)
        self.wpm_lbl.setText(f"{wpm} wpm")

        # Goals
        target_words = max(1, self.word_target_spin.value() or 1)
        self.goal_words_bar.setRange(0, target_words)
        self.goal_words_bar.setValue(max(0, words_now - self.state.start_word_count))
        self.goal_time_bar.setRange(0, total)
        self.goal_time_bar.setValue(total - remaining)

        # Idle Nuke visuals & ticks
        iw = self.settings["idle_warning_seconds"]; ir = self.settings["idle_red_grace_seconds"]; it = self.settings["idle_nuke_trigger"]; sm = self.settings["speed_multiplier"]
        yellow_window = max(1, it - iw - ir)
        raw_idle = time.time() - self.state.last_keypress_time
        idle_for = raw_idle * sm

        if self.idle_nuke_toggle.isChecked() and remaining > 0:
            if idle_for <= iw:
                self.stoplight.set_state('green', 0.0); self._last_red_tick_index = -1
            elif idle_for < iw + yellow_window:
                prog = (idle_for - iw) / float(yellow_window)
                self.stoplight.set_state('yellow', max(0.0, min(1.0, prog)))
                self._last_red_tick_index = -1
            elif idle_for < it:
                red_elapsed = idle_for - (iw + yellow_window)
                red_prog = red_elapsed / float(ir)
                self.stoplight.set_state('red', max(0.0, min(1.0, red_prog)))
                tick_index = int(red_elapsed)
                if tick_index != self._last_red_tick_index:
                    self._last_red_tick_index = tick_index
                    if self.settings["ticks_enabled"]:
                        self.beeper.tick()
            else:
                self.stoplight.set_state('red', 1.0)
                self._purge(reason="Idle Nuke: too long without typing")
                return
        else:
            self.stoplight.set_state('off', 0.0); self._last_red_tick_index = -1

        if remaining == 0:
            self._on_timeout()

    def _on_timeout(self):
        current_words = self._word_count()
        gained = current_words - self.state.start_word_count
        target = self.state.word_target
        if self.wod_toggle.isChecked():
            if (target > 0 and gained < target) or (target == 0 and gained <= 0):
                if not self.state.wod_warning_active:
                    self._show_wod_warning(gained, target); return
            else:
                self.pause_session()
        else:
            self.pause_session()

    # --- WOD banner with Panic Save ---
    def _show_wod_warning(self, gained: int, target: int):
        self.state.wod_warning_active = True
        self.pause_session()
        self.banner.show(); self._position_banner(); self.banner_anim.start()
        try:
            self.banner_panic.clicked.disconnect()
        except Exception:
            pass
        self.banner_panic.clicked.connect(self._panic_save)
        self._wod_count = int(self.settings["wod_grace_seconds"])
        if hasattr(self, "_wod_timer") and self._wod_timer.isActive(): self._wod_timer.stop()
        self._wod_timer = QtCore.QTimer(self); self._wod_timer.setInterval(1000)

        def _tick():
            self._wod_count -= 1
            if target > 0:
                msg = f"WRITE-OR-DIE: Target {target} not met (wrote {gained}). Purging in {self._wod_count+1}…"
            else:
                msg = f"WRITE-OR-DIE: No net progress. Purging in {self._wod_count+1}…"
            self.banner_label.setText(msg)
            self._position_banner()
            if self.settings["ticks_enabled"]:
                self.beeper.tick()
            if self._wod_count < 0:
                self._wod_timer.stop(); self.banner.hide(); self.banner_anim.stop(); self._wod_purge_after_countdown()
        self._wod_timer.timeout.connect(_tick); _tick(); self._wod_timer.start()

    def _panic_save(self):
        text = self.editor.toPlainText()
        if not text.strip(): return
        p = AUTO_SAVE_DIR / f"PANIC_{time.strftime('%Y-%m-%d_%H-%M-%S')}.txt"
        try:
            p.write_text(text, encoding="utf-8")
            self.banner_label.setText(f"Saved to {p.name} — purging continues…")
        except Exception:
            pass

    def _wod_purge_after_countdown(self):
        self._purge(reason="Write-or-Die: requirement not met")
        self.state.wod_warning_active = False

    # --- Editor Hooks ---
    def eventFilter(self, obj, event):
        if obj is self.editor and self.state.running:
            # IMPORTANT: do NOT reset last_keypress_time on every key event anymore.
            # Idle reset now only happens in _on_text_changed() when progress thresholds are met.
            pass
        return super().eventFilter(obj, event)

    def _on_text_changed(self):
        if self.state.initialized:
            words_now = self._word_count()
            gained = max(0, words_now - self.state.start_word_count)
            self._today_words = max(getattr(self, "_today_words", 0), gained)
            self._update_history_labels()
            self._save_state()

            # NEW: Meaningful progress gate for Idle Nuke reset
            sentences_now = self._sentence_count()
            words_added = words_now - self.state.progress_word_baseline
            sentences_added = sentences_now - self.state.progress_sentence_baseline

            if words_added >= 5 or sentences_added >= 1:
                # Only meaningful progress resets the idle timer
                self.state.last_keypress_time = time.time()
                # Advance baselines so the next reset requires more new content
                self.state.progress_word_baseline = words_now
                self.state.progress_sentence_baseline = sentences_now

    # --- Partner tools ---
    def _inspire(self):
        import random
        self.prompt_box.setPlainText(random.choice(PROMPTS))
    def _nudge(self):
        import random
        self.prompt_box.setPlainText(random.choice(NUDGES))
    def _thesaurus(self):
        cursor = self.editor.textCursor(); word = cursor.selectedText().strip()
        if not word: return
        alts = THESAURUS.get(word.lower())
        if not alts: return
        menu = QtWidgets.QMenu(self)
        for alt in alts:
            act = menu.addAction(alt); act.triggered.connect(lambda _, a=alt: self._replace_selection(a))
        menu.exec(QtGui.QCursor.pos())
    def _replace_selection(self, text: str):
        cursor = self.editor.textCursor(); cursor.insertText(text)

    # --- Save / New / Autosave ---
    def _manual_save(self):
        suggested = AUTO_SAVE_DIR / f"{time.strftime('%Y-%m-%d_%H-%M-%S')}.txt"
        path, ok = QtWidgets.QFileDialog.getSaveFileName(self, "Save Draft", str(suggested), "Text Files (*.txt)")
        if ok and path:
            Path(path).write_text(self.editor.toPlainText(), encoding="utf-8")
    def _new_doc(self):
        if self.editor.toPlainText().strip():
            m = QtWidgets.QMessageBox(self); m.setWindowTitle("New Document")
            m.setText("Start a new blank document?"); m.setInformativeText("Current content will remain unless you save over it.")
            m.setStandardButtons(QtWidgets.QMessageBox.Cancel | QtWidgets.QMessageBox.Ok)
            if m.exec() != QtWidgets.QMessageBox.Ok: return
        self.editor.clear()
    def _auto_save(self):
        if self.wod_toggle.isChecked() and not self.settings["autosave_during_wod"]: return
        text = self.editor.toPlainText()
        if not text.strip(): return
        fname = AUTO_SAVE_DIR / f"autosave_{time.strftime('%Y-%m-%d')}.txt"
        try:
            with open(fname, "w", encoding="utf-8") as f: f.write(text)
        except Exception:
            pass

    # --- Utils ---
    def _fmt_time(self, secs: int) -> str:
        m, s = divmod(int(secs), 60); return f"{m:02d}:{s:02d}"
    def _word_count(self) -> int:
        text = self.editor.toPlainText().strip()
        if not text: return 0
        return len([w for w in text.split() if any(ch.isalnum() for ch in w)])
    def _sentence_count(self) -> int:
        """
        Count ended sentences: a word char followed by . ! ? then whitespace or end.
        Simple, fast heuristic (may count abbreviations, which is acceptable here).
        """
        text = self.editor.toPlainText()
        return len(re.findall(r'[A-Za-z0-9][.!?](?=\s|$)', text))
    def _purge(self, reason: str):
        self.editor.clear(); self.mode_lbl.setText("Purged"); self.pause_session()

# ---------------- Entrypoint ----------------
def main():
    app = QtWidgets.QApplication(sys.argv)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling)

    win = FocusForge()

    # Launch fullscreen by default (use F11 to toggle back)
    win.showFullScreen()
    win._is_fullscreen = True  # keep the F11 toggle logic in sync

    win.clock_lbl.setText(win._fmt_time(win.duration_spin.value()*60))
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
