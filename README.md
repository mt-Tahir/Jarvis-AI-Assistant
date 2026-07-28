# J.A.R.V.I.S. — AI Assistant v2.0

A voice-enabled AI assistant that controls your laptop and browser.

## Quick Start (Windows)

1. Run `setup.bat` — installs all packages
2. Edit `.env` — add at least one API key (Groq is free: https://console.groq.com)
3. Run `run.bat` — JARVIS launches

## Quick Start (Linux / macOS)

```bash
bash setup.sh
# Edit .env with your API key
bash run.sh
```

---

## All Voice Commands

### 🌐 Open Websites (37 sites supported)
| Say... | Opens... |
|--------|---------|
| "open youtube" | YouTube |
| "open google" | Google |
| "open gmail" | Gmail |
| "open netflix" | Netflix |
| "open spotify" | Spotify |
| "open whatsapp" | WhatsApp Web |
| "open chatgpt" | ChatGPT |
| "open github" | GitHub |
| "open instagram" | Instagram |
| "open facebook" | Facebook |
| ...and 27 more | ... |

### 🔍 YouTube Search
| Say... | Does... |
|--------|---------|
| "search youtube for lo-fi music" | Opens YouTube search results |
| "play Eminem on youtube" | Searches YouTube for Eminem |

### 🖥️ Open Apps (Windows — 33 apps supported)
| Say... | Opens... |
|--------|---------|
| "open notepad" | Notepad |
| "open calculator" | Calculator |
| "open chrome" | Google Chrome |
| "open settings" | Windows Settings |
| "open task manager" | Task Manager |
| "open vs code" | Visual Studio Code |
| "open command prompt" | CMD |

### 📁 File Manager
| Say... | Does... |
|--------|---------|
| "open downloads" | Opens Downloads folder |
| "open desktop" | Opens Desktop folder |
| "open documents" | Opens Documents folder |
| "open pictures" | Opens Pictures folder |
| "open music" | Opens Music folder |
| "open videos" | Opens Videos folder |

### ❌ Close Apps
| Say... | Does... |
|--------|---------|
| "close chrome" | Closes Chrome |
| "close notepad" | Closes Notepad |
| "kill spotify" | Force closes Spotify |
| "quit vlc" | Closes VLC |

### 📸 Screenshot
| Say... | Does... |
|--------|---------|
| "take a screenshot" | Saves screenshot to Desktop |
| "capture screen" | Saves screenshot to Desktop |

### 🔋 Battery
| Say... | Does... |
|--------|---------|
| "what is my battery" | Shows battery % and time remaining |
| "how much battery do I have" | Shows battery status |
| "am I charging" | Shows charging status |

### 🌐 Network / WiFi
| Say... | Does... |
|--------|---------|
| "what is my IP address" | Shows local IP |
| "what wifi am I on" | Shows WiFi network name |
| "network info" | Shows full network info |

### 📋 Clipboard
| Say... | Does... |
|--------|---------|
| "read clipboard" | Reads what you copied |
| "what did I copy" | Shows clipboard content |

### ⏰ Reminders & Alarms
| Say... | Does... |
|--------|---------|
| "remind me to call mom in 30 minutes" | Sets a reminder |
| "set alarm for 10 minutes" | Sets an alarm |
| "remind me tomorrow at 9am to exercise" | Smart reminder |

### 🔊 Volume
| Say... | Does... |
|--------|---------|
| "mute" | Mutes system volume |
| "volume 50%" | Sets volume to 50% |
| "volume up" | Increases volume |

### 💻 Power
| Say... | Does... |
|--------|---------|
| "shutdown" | Shuts down in 1 minute |
| "restart" | Restarts in 1 minute |
| "sleep" | Puts PC to sleep |
| "lock" | Locks the screen |

### 🔍 Web Search
| Say... | Does... |
|--------|---------|
| "search for Python tutorials" | DuckDuckGo search |
| "google how to cook pasta" | Web search |

### 🤖 AI Chat (needs API key)
| Say... | Does... |
|--------|---------|
| "what is the capital of France" | AI answers |
| "write me a poem" | AI generates poem |
| "explain quantum physics" | AI explains |

---

## API Keys (all optional)

| Key | Purpose | Get free at |
|-----|---------|-------------|
| `GROQ_API_KEY` | AI chatbot (recommended) | console.groq.com |
| `OPENAI_API_KEY` | GPT-4 chatbot + image gen | platform.openai.com |
| `GEMINI_API_KEY` | Google AI chatbot | aistudio.google.com |
| `ELEVENLABS_API_KEY` | High-quality voice | elevenlabs.io |

Without any keys JARVIS still works — DuckDuckGo search, pyttsx3 voice, stub chatbot, and all laptop control features.

---

## Requirements
- Python 3.10+
- Windows 10/11 (also works on macOS and Linux)
