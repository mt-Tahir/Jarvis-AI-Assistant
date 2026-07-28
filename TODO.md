# JARVIS — What Works & What Doesn't

## ✅ WORKS — Ready to use right now

### 🧠 AI Brain (requires GROQ_API_KEY in .env)
- [x] Smart AI answers using llama-3.3-70b (best free model on Groq)
- [x] Full sentence, complete answers — no cutoffs
- [x] Remembers conversation history in the session
- [x] Knows today's date and time automatically
- [x] Addresses you as "Sir" like the real JARVIS

### 🌐 Automatic Web Search
- [x] Say "search for latest AI news" → searches DuckDuckGo
- [x] Ask about "latest", "current", "today", "news", "price of" → auto-searches
- [x] Combines search results with AI to give a proper answer
- [x] No Google API key needed (uses DuckDuckGo free)

### 🖥️ Laptop / Windows Control
- [x] **Open VS Code** — "open vs code" or "open visual studio code"
- [x] **Open Chrome** — "open chrome"
- [x] **Open Firefox, Edge, Notepad, Calculator, Paint** — all work
- [x] **Open Discord, Spotify, Steam, Zoom, Teams** — all work
- [x] **Open websites** — "open youtube", "open gmail", "open github" (50+ sites)
- [x] **Open folders** — "open downloads", "open desktop", "open documents"
- [x] **Shutdown** — "shutdown" (30 second delay, safe)
- [x] **Restart** — "restart" (30 second delay)
- [x] **Sleep** — "sleep" or "sleep mode"
- [x] **Lock screen** — "lock" or "lock screen"
- [x] **Log off** — "log off" or "sign out"
- [x] **Mute / unmute** — "mute", "unmute"
- [x] **Set volume** — "volume 50 percent"
- [x] **Screenshot** — "take a screenshot" (saves to Desktop)
- [x] **Battery status** — "what is my battery", "battery status"
- [x] **WiFi info** — "what wifi am I on", "what is my ip"
- [x] **System info** — "system info", "disk space", "system stats"
- [x] **WiFi on/off** — "turn off wifi", "turn on wifi" (needs admin)
- [x] **Brightness** — "brightness 70%", "brightness max" (needs admin)
- [x] **Close apps** — "close chrome", "close spotify", "kill discord"
- [x] **Empty Recycle Bin** — "empty recycle bin"
- [x] **YouTube search** — "search youtube for lo-fi music"
- [x] **Read clipboard** — "read clipboard"
- [x] **Set reminders** — "remind me to call mom in 30 minutes"
- [x] **Set alarms** — "set alarm for 10 minutes"

### 🖼️ GUI Panel
- [x] Live system monitor (CPU, RAM, Disk, Battery gauges)
- [x] Network upload/download speed
- [x] CPU temperature and frequency
- [x] Running process count and uptime
- [x] Auto-refreshes every 1.5 seconds

### 🎤 Voice Input
- [x] Click microphone button to speak
- [x] Type and press Ctrl+Enter to send
- [x] Voice-to-text (requires internet + speech_recognition)

---

## ❌ NOT WORKING — Needs additional setup

### Smart Home / IoT
- [ ] "Turn on the lights" — not implemented (needs smart bulb API like Philips Hue)
- [ ] "Turn on AC" — not implemented (needs smart home hub)

### Media Control
- [ ] "Play next song" / "pause music" — media key workaround only (Spotify API not connected)
- [ ] "Play X song on Spotify" — opens Spotify website only, doesn't control the app

### Face Recognition
- [ ] "Who is this person?" on camera — not implemented

### Email
- [ ] "Read my emails" — not implemented (needs Gmail API)
- [ ] "Send email to X" — not implemented (needs SMTP setup)

### Phone / SMS
- [ ] "Call X", "Send message to X" — not implemented (no phone integration)

### Calendar
- [ ] "What's on my calendar" — not implemented (needs Google Calendar API)
- [ ] "Schedule a meeting" — not implemented

### Real-time Weather
- [ ] "What's the weather today?" — uses web search (text results, not visual)
- [ ] Add OPENWEATHER_API_KEY for better weather (not yet integrated)

### Image Generation
- [ ] "Generate image of..." — requires OPENAI_API_KEY (not free)

### Voice (TTS)
- [ ] JARVIS speaking back — requires ELEVENLABS_API_KEY or pyttsx3 setup

---

## 🔧 HOW TO MAKE MORE THINGS WORK

### Get better AI (already set up, just need key):
1. Go to **console.groq.com** → free signup → create API key
2. Open `.env` → add: `GROQ_API_KEY=your_key_here`
3. Restart JARVIS

### Get voice speech (JARVIS speaks back):
1. Go to **elevenlabs.io** → free signup → get API key
2. Open `.env` → add: `ELEVENLABS_API_KEY=your_key_here`
3. Add: `ELEVENLABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM` (or pick a voice from their site)
4. Restart JARVIS

### Fix brightness/WiFi toggle (needs admin):
- Right-click `run.bat` → **Run as Administrator**

---

## 💬 EXAMPLE COMMANDS THAT WORK

```
"open vs code"
"open chrome"
"shutdown"
"restart"
"lock"
"volume 50 percent"
"mute"
"take a screenshot"
"what is my battery"
"system info"
"disk space"
"open downloads"
"open desktop"
"close chrome"
"search youtube for lo-fi music"
"search for latest news about AI"
"what is Python used for"
"who invented the internet"
"brightness 80%"
"turn off wifi"
"remind me to drink water in 20 minutes"
"read clipboard"
"what wifi am I on"
```
