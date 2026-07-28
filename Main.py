# Main.py
"""
J.A.R.V.I.S. – Fully Integrated Application
Entry point that orchestrates all modules.
"""

import sys
import signal
import logging
import os
from pathlib import Path

# Load .env FIRST so all os.getenv() calls see the values
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env", override=True)
except ImportError:
    pass

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QThread, pyqtSignal, QObject, QTimer

from Backend.HybridRouter import HybridRouter
from Backend.IntentUnderstanding import IntentUnderstanding

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("jarvis.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Backend imports — each wrapped individually so one bad module can't kill startup
# ---------------------------------------------------------------------------
def _safe_import(module_path: str, class_name: str, fallback):
    try:
        mod = __import__(module_path, fromlist=[class_name])
        return getattr(mod, class_name)
    except Exception as exc:
        logger.warning(f"Could not import {module_path}.{class_name}: {exc}")
        return fallback


# ---- Stub classes ---------------------------------------------------------
class _StubSTT:
    def start_listening(self): pass
    def stop_listening(self): pass
    def stop(self): pass


class _StubTTS:
    _playback_handle = None
    def speak(self, text: str): print(f"[TTS] {text}")
    def stop(self): pass


class _StubSearch:
    def query(self, q: str) -> str:
        return f"(Search unavailable) You asked: '{q}'"


class _StubAutomation:
    def execute(self, cmd: str) -> str:
        return f"(Automation unavailable) Command: '{cmd}'"


class _StubImageGen:
    def generate(self, prompt: str) -> str:
        return "(Image generation unavailable — no OPENAI_API_KEY set)"


class _StubChatbot:
    def send_message(self, text: str) -> str:
        return (
            f"(Chatbot unavailable) You said: '{text}'. "
            "Open Settings (⚙) and add an API key to enable real AI responses."
        )


# ---- Actual class references (not instances) ------------------------------
MemoryManagerCls        = _safe_import("Backend.MemoryManager",        "MemoryManager",        None)
SpeechToTextCls         = _safe_import("Backend.SpeechToText",         "SpeechToText",         _StubSTT)
TextToSpeechCls         = _safe_import("Backend.TextToSpeech",         "TextToSpeech",         _StubTTS)
RealtimeSearchEngineCls = _safe_import("Backend.RealtimeSearchEngine", "RealtimeSearchEngine", _StubSearch)
AutomationCls           = _safe_import("Backend.Automation",           "Automation",           _StubAutomation)
ImageGenerationCls      = _safe_import("Backend.ImageGeneration",      "ImageGeneration",      _StubImageGen)
ChatbotCls              = _safe_import("Backend.Chatbot",              "Chatbot",              _StubChatbot)
WakeWordDetectorCls     = _safe_import("Backend.WakeWordDetector",     "WakeWordDetector",     None)

# ---- GUI ------------------------------------------------------------------
try:
    from Frontend.GUI import JarvisGUI
except Exception as exc:
    logger.critical(f"Failed to import JarvisGUI: {exc}")
    raise


# ===========================================================================
#  JARVIS BRAIN
# ===========================================================================
class JarvisBrain:
    def __init__(self, memory, stt, tts, search, automation, image_gen, chatbot,
                 reminder_engine=None):
        self.memory          = memory
        self.stt             = stt
        self.tts             = tts
        self.search          = search
        self.automation      = automation
        self.image_gen       = image_gen
        self.chatbot         = chatbot
        self.reminder_engine = reminder_engine
        self.username        = memory.get_preference("username", "Sir") if memory else "Sir"
        self.theme           = memory.get_preference("theme",    "dark") if memory else "dark"

        # Plugin engine — auto-discovers Plugins/*.py
        try:
            from Plugins.PluginManager import PluginManager
            self.plugins = PluginManager()
            self.plugins.inject(memory=memory, tts=tts)
            logger.info(f"PluginManager ready — {len(self.plugins.list_plugins())} plugin(s).")
        except Exception as exc:
            logger.warning(f"PluginManager unavailable: {exc}")
            self.plugins = None

        self.hybrid_router = HybridRouter(
            cache_file=str(Path(__file__).resolve().parent / "Files" / "hybrid_cache.json"),
            log_dir=str(Path(__file__).resolve().parent / "Files" / "logs"),
            developer_mode=bool(os.getenv("developer_mode", "").strip().lower() in {"1", "true", "yes", "on"}),
        )
        self.intent_understanding = IntentUnderstanding(memory=memory)

        logger.info("JarvisBrain initialized.")

    # Keywords that always route to automation
    _AUTOMATION_WORDS = (
        "set alarm", "set timer", "turn on", "turn off",
        "open ", "launch ", "start ", "run ",
        "volume", "mute", "unmute",
        "shutdown", "shut down", "restart", "reboot",
        "sleep mode", "hibernate", "lock screen", "lock my",
        "log off", "logoff", "sign out",
        "screenshot", "screen shot", "capture screen",
        "battery", "power level", "how much battery",
        "ip address", "my ip", "what wifi", "network info",
        "wifi on", "wifi off", "turn on wifi", "turn off wifi",
        "close ", "kill ", "terminate ", "end process",
        "open downloads", "open desktop", "open documents",
        "open pictures", "open music", "open videos", "open folder",
        "search youtube", "youtube search", "play on youtube",
        "play youtube", "find on youtube",
        "clipboard", "read clipboard",
        "brightness", "system info", "disk space", "system stats",
        "empty recycle", "empty trash",
        "task manager", "open task manager",
        "remind me", "set reminder",
    )

    # Keywords that strongly suggest a live web search is needed
    _SEARCH_WORDS = (
        "latest", "current", "today", "right now", "live",
        "news", "price of", "stock price", "weather",
        "who won", "results of", "score of",
        "what happened", "recently", "just announced",
        "this week", "this month", "2024", "2025", "2026",
    )

    # Explicit search trigger words
    _EXPLICIT_SEARCH = (
        "search for", "google ", "search the web", "look up",
        "find information", "search online",
    )

    def process(self, user_text: str) -> str:
        logger.info(f"Processing: {user_text}")
        lower = user_text.lower().strip()

        # 1 ── Plugin router (highest priority)
        if self.plugins:
            handled, plugin_response = self.plugins.handle(user_text)
            if handled:
                response = plugin_response
                self._persist(user_text, response)
                self.tts.speak(response)
                return response

        # 2 ── Intent understanding and memory learning
        understanding = self.intent_understanding.learn(user_text)
        if self.hybrid_router.developer_mode:
            logger.info("Intent understanding: %s", understanding)

        # 3 ── Hybrid routing layer
        mode, details = self.hybrid_router.route(understanding["corrected_intent"])
        if self.hybrid_router.developer_mode:
            logger.info("Hybrid route: %s (%s)", mode, details)

        # 4 ── Greetings
        if any(g in lower for g in ("hello jarvis", "hey jarvis", "hi jarvis",
                                     "hello", "hey there", "good morning",
                                     "good afternoon", "good evening")) \
                and len(lower) < 30:
            response = f"Hello, {self.username}. How can I assist you today?"

        # 5 ── Smart Reminders (intercept before automation)
        elif self.reminder_engine and _is_reminder(lower):
            response = self.reminder_engine.add(user_text)

        # 6 ── Automation commands
        elif any(w in lower for w in self._AUTOMATION_WORDS):
            response = self.automation.execute(user_text)

        # 7 ── Explicit web search request
        elif any(w in lower for w in self._EXPLICIT_SEARCH):
            query = lower
            for w in self._EXPLICIT_SEARCH:
                query = query.replace(w, "")
            query = query.strip()
            if query:
                response = self._do_search(query)
            else:
                response = "What would you like me to search for, Sir?"

        # 8 ── Questions that likely need live / current info → auto-search + AI
        elif any(w in lower for w in self._SEARCH_WORDS):
            search_result = self._do_search(user_text)
            enriched = (
                f"The user asked: {user_text}\n\n"
                f"Here are live web search results to help answer:\n{search_result}\n\n"
                f"Please summarise this into a clear, helpful response."
            )
            response = self.chatbot.send_message(enriched)

        # 9 ── Hybrid fallback for general requests
        elif mode == "offline":
            response = self.hybrid_router.respond(understanding["corrected_intent"], chatbot=lambda text: self.chatbot.send_message(text))

        # 10 ── Image generation
        elif any(w in lower for w in ("generate image", "create image", "make an image", "draw me")):
            prompt = lower
            for w in ("generate image", "create image", "make an image", "draw me", "draw"):
                prompt = prompt.replace(w, "")
            prompt = prompt.strip()
            if prompt:
                path = self.image_gen.generate(prompt)
                response = f"Image generated and saved: {path}"
            else:
                response = "Please describe the image you want me to generate, Sir."

        # 11 ── General chatbot (AI fallback for everything else)
        else:
            response = self.chatbot.send_message(understanding["corrected_intent"])

        self._persist(user_text, response)
        self.tts.speak(response)
        return response

    def _do_search(self, query: str) -> str:
        """Run a web search and return formatted results."""
        try:
            result = self.search.query(query)
            if result and "unavailable" not in result.lower():
                return result
            return f"Search returned no results for '{query}'."
        except Exception as exc:
            logger.warning(f"Search error: {exc}")
            return f"Search failed: {exc}"

    def _persist(self, user_text: str, response: str):
        if self.memory:
            self.memory.add_conversation_entry(
                session_id="current",
                user_message=user_text,
                assistant_message=response,
            )
            self.memory.save_memory()

    def shutdown(self):
        if self.plugins:
            self.plugins.shutdown()


def _is_reminder(lower: str) -> bool:
    try:
        from Backend.ReminderEngine import is_reminder_intent
        return is_reminder_intent(lower)
    except Exception:
        return any(p in lower for p in ("remind me", "set a reminder", "set reminder",
                                        "don't let me forget", "remember to"))


# ===========================================================================
#  BACKEND WORKER
# ===========================================================================
class BackendWorker(QObject):
    user_transcript  = pyqtSignal(str)
    jarvis_response  = pyqtSignal(str)
    status_changed   = pyqtSignal(str)
    search_status    = pyqtSignal(str)
    ai_activity      = pyqtSignal(bool)
    reminder_alert   = pyqtSignal(str)   # emitted when a reminder fires → GUI popup
    wake_word_detected = pyqtSignal()    # emitted each time "Hey JARVIS" is heard

    def __init__(self):
        super().__init__()
        self.running      = False
        self.is_listening = False
        self._build_services()
        logger.info("Backend worker initialized.")

    # ------------------------------------------------------------------
    def _build_services(self):
        """Instantiate / re-instantiate all services (called on startup or settings change)."""
        self.memory        = MemoryManagerCls("Files") if MemoryManagerCls else None
        self.stt           = self._init("STT",       SpeechToTextCls,         _StubSTT)
        self.tts           = self._init("TTS",       TextToSpeechCls,         _StubTTS)
        self.search        = self._init("Search",    RealtimeSearchEngineCls, _StubSearch)
        self.automation    = self._init("Automation",AutomationCls,           _StubAutomation)
        self.image_gen     = self._init("ImageGen",  ImageGenerationCls,      _StubImageGen)
        self.chatbot       = self._init("Chatbot",   ChatbotCls,              _StubChatbot)


        self.wake_detector = None
        if WakeWordDetectorCls:
            try:
                self.wake_detector = WakeWordDetectorCls(
                    callback=self.on_wake_word,
                    keyword="jarvis",
                    sensitivity=0.5,
                )
            except Exception as exc:
                logger.warning(f"WakeWordDetector init failed: {exc}")

        # Daily briefing scheduler
        self.briefing = None
        try:
            from Backend.DailyBriefing import DailyBriefing
            self.briefing = DailyBriefing(tts=self.tts, memory=self.memory)
            self.briefing.from_env()
        except Exception as exc:
            logger.warning(f"DailyBriefing init failed: {exc}")

        # Smart reminder engine
        self.reminders = None
        try:
            from Backend.ReminderEngine import ReminderEngine
            self.reminders = ReminderEngine(
                memory   = self.memory,
                tts      = self.tts,
                on_alert = self.reminder_alert.emit,
            )
        except Exception as exc:
            logger.warning(f"ReminderEngine init failed: {exc}")

        self.brain = JarvisBrain(
            memory          = self.memory,
            stt             = self.stt,   tts    = self.tts,
            search          = self.search, automation = self.automation,
            image_gen       = self.image_gen, chatbot = self.chatbot,
            reminder_engine = self.reminders,
        )

        if hasattr(self.stt, "transcript_signal") and self.stt.transcript_signal:
            self.stt.transcript_signal.connect(self.on_user_speech)
        else:
            if not hasattr(self, "sim_timer"):
                self.sim_timer = QTimer()
                self.sim_timer.timeout.connect(self.simulate_speech)
                self.sim_timer.setSingleShot(False)

    @staticmethod
    def _init(name: str, cls, fallback_cls):
        try:
            return cls()
        except Exception as exc:
            logger.warning(f"{name} init failed ({exc}); using stub.")
            return fallback_cls()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def start(self):
        self.running = True
        self.status_changed.emit("idle")
        self.ai_activity.emit(False)
        self.search_status.emit("Idle")
        if self.wake_detector:
            if not self.wake_detector.start():
                logger.warning("Wake-word detector failed to start. Using manual mode.")

        # Auto-start listening if preference set
        autostart = os.getenv("JARVIS_AUTOSTART_LISTEN", "").lower() in ("1", "true", "yes")
        if autostart:
            QTimer.singleShot(500, self.start_listening)

        # Start daily briefing scheduler
        if self.briefing:
            self.briefing.start()

        # Start reminder scheduler (fires overdue reminders immediately too)
        if self.reminders:
            self.reminders.start()

        logger.info("Backend worker started.")

    def on_voice_mute_toggled(self, muted: bool):
        """Called when user clicks the 🔊/🔇 button in the GUI."""
        if hasattr(self.tts, "set_muted"):
            self.tts.set_muted(muted)
        logger.info(f"TTS {'muted' if muted else 'unmuted'} by user.")

    def stop(self):
        self.running = False
        self.stop_listening()
        self._safe_stop("WakeWordDetector", self.wake_detector)
        self._safe_stop("STT", self.stt)
        self._safe_stop("TTS", self.tts)
        # Cleanly shut down the pyttsx3 worker thread
        if hasattr(self.tts, "shutdown"):
            try:
                self.tts.shutdown()
            except Exception:
                pass
        if self.briefing:
            try:
                self.briefing.stop()
            except Exception as exc:
                logger.warning(f"DailyBriefing stop error: {exc}")
        if self.reminders:
            try:
                self.reminders.stop()
            except Exception as exc:
                logger.warning(f"ReminderEngine stop error: {exc}")
        if self.memory:
            try:
                self.memory.save_memory()
            except Exception as exc:
                logger.warning(f"Memory save error: {exc}")
        logger.info("Backend worker stopped.")

    @staticmethod
    def _safe_stop(name: str, obj):
        if obj and hasattr(obj, "stop"):
            try:
                obj.stop()
            except Exception as exc:
                logger.warning(f"{name} stop error (ignored): {exc}")

    # ------------------------------------------------------------------
    # Settings hot-reload
    # ------------------------------------------------------------------
    def on_settings_changed(self, updates: dict):
        """
        Called when the user saves settings.
        Re-builds services that depend on the changed keys so the new
        configuration takes effect immediately (no restart needed for
        services that read os.environ at instantiation time).
        """
        logger.info("Settings changed — reloading affected services.")
        was_listening = self.is_listening
        if was_listening:
            self.stop_listening()

        # Selectively rebuild only the affected services
        ai_keys  = {"OPENAI_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY"}
        tts_keys = {"ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID"}
        srch_keys= {"GOOGLE_API_KEY", "GOOGLE_SEARCH_ENGINE_ID"}
        img_keys = {"OPENAI_API_KEY"}
        changed  = set(updates.keys())

        if changed & (ai_keys | img_keys):
            self.chatbot   = self._init("Chatbot",   ChatbotCls,        _StubChatbot)
            self.image_gen = self._init("ImageGen",  ImageGenerationCls,_StubImageGen)
        if changed & tts_keys:
            self._safe_stop("TTS", self.tts)
            self.tts = self._init("TTS", TextToSpeechCls, _StubTTS)
        if changed & srch_keys:
            self.search = self._init("Search", RealtimeSearchEngineCls, _StubSearch)

        # Update username preference
        if "JARVIS_USERNAME" in updates and updates["JARVIS_USERNAME"]:
            if self.memory:
                self.memory.set_preference("username", updates["JARVIS_USERNAME"])
            self.brain.username = updates["JARVIS_USERNAME"]

        # Rebuild brain with refreshed services
        self.brain.tts      = self.tts
        self.brain.search   = self.search
        self.brain.chatbot  = self.chatbot
        self.brain.image_gen= self.image_gen

        if was_listening:
            self.start_listening()

        logger.info("Services reloaded after settings change.")

    # ------------------------------------------------------------------
    # Listening control
    # ------------------------------------------------------------------
    def start_listening(self):
        if self.is_listening:
            return
        self.is_listening = True
        self.status_changed.emit("listening")
        self.ai_activity.emit(True)
        self.search_status.emit("Listening…")
        if hasattr(self.stt, "start_listening"):
            self.stt.start_listening()
        elif hasattr(self, "sim_timer"):
            self.sim_timer.start(3000)
        logger.info("Listening started.")

    def stop_listening(self):
        if not self.is_listening:
            return
        self.is_listening = False
        self.status_changed.emit("idle")
        self.ai_activity.emit(False)
        self.search_status.emit("Idle")
        if hasattr(self.stt, "stop_listening"):
            self.stt.stop_listening()
        elif hasattr(self, "sim_timer"):
            self.sim_timer.stop()
        logger.info("Listening stopped.")

    def on_wake_word(self):
        """Called from the WakeWordDetector background thread when 'Hey JARVIS' is heard."""
        logger.info("Wake word detected – activating listening.")
        self.wake_word_detected.emit()   # → GUI flash (thread-safe via Qt signal)
        self.start_listening()

    # ------------------------------------------------------------------
    # Speech & response
    # ------------------------------------------------------------------
    def on_user_speech(self, text: str):
        if not self.running or not text.strip():
            return
        self.user_transcript.emit(text)
        self.status_changed.emit("processing")
        self.ai_activity.emit(True)
        self.search_status.emit("Processing…")
        try:
            response = self.brain.process(text)
            self.jarvis_response.emit(response)
            self.status_changed.emit("speaking")
            self.search_status.emit("Idle")
            QTimer.singleShot(1500, self._after_speaking)
            # Auto-compress memory if session is getting long
            QTimer.singleShot(200, self._maybe_compress_memory)
        except Exception as exc:
            logger.error(f"Error processing query: {exc}")
            self.jarvis_response.emit(f"Error: {exc}")
            self.status_changed.emit("idle")
            self.ai_activity.emit(False)

    def _maybe_compress_memory(self):
        """Auto-compress the current session when it exceeds threshold."""
        if not self.memory:
            return
        try:
            from Backend.MemorySummarizer import should_compress, compress_and_trim
            entries = self.memory.get_conversation("current")
            if not should_compress(entries):
                return
            trimmed, summary = compress_and_trim(entries)
            if summary:
                self.memory.replace_session_entries("current", trimmed)
                self.memory.add_summary(summary)
                # Refresh chatbot context with the new merged facts
                ctx = self.memory.get_context_for_chatbot()
                if hasattr(self.chatbot, "set_memory_context"):
                    self.chatbot.set_memory_context(ctx)
                logger.info(
                    f"Auto-compressed {summary['turns_compressed']} turns "
                    f"({summary['method']} mode)."
                )
        except Exception as exc:
            logger.warning(f"Memory auto-compress error: {exc}")

    def _after_speaking(self):
        if self.is_listening and self.running:
            self.status_changed.emit("listening")
            self.ai_activity.emit(True)
            self.search_status.emit("Listening…")
        else:
            self.status_changed.emit("idle")
            self.ai_activity.emit(False)

    def simulate_speech(self):
        import random
        phrases = [
            "Hello Jarvis, how are you?",
            "What time is it?",
            "Search for AI news.",
            "Set a reminder for 5 minutes.",
        ]
        self.on_user_speech(random.choice(phrases))


# ===========================================================================
#  APPLICATION CLASS
# ===========================================================================
class JarvisApplication(QApplication):
    def __init__(self, argv):
        super().__init__(argv)
        self.worker_thread = None
        self.worker        = None
        self.gui           = None
        self._last_text    = None

    def setup(self):
        # GUI
        self.gui = JarvisGUI()
        self.gui.show()

        # Worker thread
        self.worker_thread = QThread()
        self.worker = BackendWorker()
        self.worker.moveToThread(self.worker_thread)

        # Worker → GUI
        self.worker.user_transcript.connect(self.gui.user_text.append_text)
        self.worker.jarvis_response.connect(self.gui.jarvis_text.append_text)
        self.worker.status_changed.connect(self._update_status)
        self.worker.status_changed.connect(self.gui.waveform.set_state)
        self.worker.search_status.connect(self.gui.search_status.setText)
        self.worker.ai_activity.connect(self._update_ai_indicator)

        # Pass briefing engine reference to GUI (for dialog live preview)
        if self.worker.briefing:
            self.gui.set_briefing_engine(self.worker.briefing)

        # Reminder alert → GUI popup (thread-safe via Qt signal)
        self.worker.reminder_alert.connect(self.gui.show_reminder_alert)

        # Settings changes → worker hot-reload
        self.gui.settings_changed.connect(self.worker.on_settings_changed)

        # Voice mute toggle → TTS
        self.gui.voice_mute_toggled.connect(self.worker.on_voice_mute_toggled)

        # Wake word → GUI flash + status bar
        self.worker.wake_word_detected.connect(self.gui.flash_wake_detected)
        self.worker.wake_word_detected.connect(
            lambda: self.gui.status_label.setText("Status: Heard you!")
        )

        # Trained wake phrase → detector hot-reload
        self.gui.train_btn  # ensure attribute exists before connecting
        self.gui._on_phrase_trained  # defined in JarvisGUI
        if hasattr(self.worker, "wake_detector") and self.worker.wake_detector:
            self.gui.phrase_trained_signal = None  # placeholder; wired via dialog
        # VoiceTrainerDialog emits phrase_trained → JarvisGUI._on_phrase_trained
        # and we also reload the WakeWordDetector models at that point
        def _reload_wake_models(phrase: str):
            if hasattr(self.worker, "wake_detector") and self.worker.wake_detector:
                try:
                    self.worker.wake_detector.reload_trained_models()
                    logger.info(f"WakeWordDetector reloaded for phrase: '{phrase}'")
                except Exception as exc:
                    logger.warning(f"WakeWordDetector reload error: {exc}")
        self.gui._reload_wake_models = _reload_wake_models

        # GUI controls → worker
        self.gui.mic_btn.clicked.connect(self._toggle_listening)
        self.gui.send_btn.clicked.connect(self._on_send_clicked)

        # Start thread
        self.worker_thread.started.connect(self.worker.start)
        self.worker_thread.start()

        # Enable wake word indicator in GUI if enabled in .env
        wake_enabled = os.getenv("JARVIS_WAKE_WORD_ENABLED", "1").strip() in ("1", "true", "yes")
        if wake_enabled and hasattr(self.worker, "wake_detector") and self.worker.wake_detector:
            self.gui.set_wake_active(True)
            logger.info("Wake-word indicator active — say 'Hey JARVIS' to activate.")
        else:
            self.gui.set_wake_active(False)

        self.aboutToQuit.connect(self.shutdown)
        logger.info("Application ready.")

    # ------------------------------------------------------------------
    def _on_send_clicked(self):
        if not hasattr(self.gui, "input_box"):
            return
        text = self.gui.input_box.toPlainText().strip()
        if not text or text == self._last_text:
            return
        self._last_text = text
        try:
            self.gui.input_box.clear()
        except Exception:
            pass
        self.worker.on_user_speech(text)

    def _toggle_listening(self):
        if self.gui.mic_btn.is_listening:
            self.worker.start_listening()
        else:
            self.worker.stop_listening()

    def _update_ai_indicator(self, is_active: bool):
        if is_active:
            self.gui.ai_indicator.setText("AI: ACTIVE")
            self.gui.ai_indicator.setStyleSheet(
                "color: rgb(0,255,150); font-size:12px; font-weight:bold;"
            )
        else:
            self.gui.ai_indicator.setText("AI: IDLE")
            self.gui.ai_indicator.setStyleSheet("color:#88ddff; font-size:12px;")

    def _update_status(self, status: str):
        labels = {
            "idle":       "Idle",
            "listening":  "Listening…",
            "processing": "Processing…",
            "speaking":   "Speaking…",
        }
        self.gui.status_label.setText(f"Status: {labels.get(status, status)}")
        self.gui.status_indicator.set_status(status)

    def shutdown(self):
        logger.info("Shutting down…")
        if self.worker:
            try:
                self.worker.stop()
            except Exception as exc:
                logger.error(f"Worker stop error: {exc}")
        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait(3000)
        logger.info("Shutdown complete.")


# ===========================================================================
#  ENTRY POINT
# ===========================================================================
def _exception_hook(exc_type, exc_value, exc_tb):
    logger.critical("Unhandled exception", exc_info=(exc_type, exc_value, exc_tb))
    QApplication.quit()


def main():
    sys.excepthook = _exception_hook
    signal.signal(signal.SIGINT, lambda sig, frame: QApplication.quit())
    app = JarvisApplication(sys.argv)
    app.setup()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
