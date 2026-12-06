# Visual Tutor

A robot tutor with a monitor. You type a question, it writes a short lesson, speaks it out loud
and draws the idea on the screen while it talks: boxes, stacks, rows, cycles, "types" trees and small pictures.

## How it works

1. `script.js` sends the question to the `/lesson` route in `server.py`.
2. A writer model (`openai/gpt-oss-120b` on Groq) returns JSON: a `mode` (chat or lesson), the `lines` (sentences) and the `draws` (one drawing per sentence).
3. `images.py` makes a second call to a smaller model (`openai/gpt-oss-20b`) that picks up to 3 pictures from a menu of 14. Python adds a random opening picture.
4. `director.py` builds one "beat" per sentence (style, duration, picture, shapes, board wipe). `diagram.py` calculates the shape positions.
5. `script.js` plays the beats: the browser's own `speechSynthesis` speaks each sentence while the robot's mouth moves and the shapes are drawn.

The AI only suggests. Python checks every answer (`clean_lines`, `check_draw`, `check_images`), and if anything fails the page gets a safe fallback reply.

## Files

| File | Job |
| --- | --- |
| `server.py` | FastAPI server, writer prompt, validation, `/lesson` route |
| `images.py` | picture menu, second model call, checking its picks |
| `director.py` | plans how each sentence is shown |
| `diagram.py` | layout maths for every drawing type |
| `script.js` | drawing, robot animation, voice, playing the beats |
| `index.html`, `style.css` | the robot, the monitor and the page style |
| `images/` | the PNG pictures |

## Run it

1. Install Python 3 and create a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Create a file named `.env` next to `server.py` with your Groq API key (get one at console.groq.com):
   ```
   GROQ_API_KEY=your_key_here
   ```
3. Start the server:
   ```
   uvicorn server:app --reload
   ```
4. Open `public/index.html` in the browser (the page calls the server at `http://127.0.0.1:8000`).

Notes: the voice uses the browser's built-in speech voices, so it sounds different on different
computers. The Fredoka font is loaded from Google Fonts and needs internet. Never upload your `.env`.
