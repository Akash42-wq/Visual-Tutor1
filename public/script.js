// =====================================================
// 1. THE SCREEN: find the text element on the monitor
// =====================================================
const text = document.getElementById("screen-text");
const monitor = document.querySelector(".monitor");   // the monitor frame (we resize it)
const screenBox = document.querySelector(".screen");  // the screen area (gets the "drawing" class)
const canvas = document.getElementById("canvas");     // the whiteboard (an SVG)
const SVG_NS = "http://www.w3.org/2000/svg";          // SVG elements need this "address" to be created

// where the server lives: on your computer (file or localhost page) it is uvicorn on port 8000; on Vercel it is the same site
const API = (location.protocol === "file:" || location.hostname === "127.0.0.1" || location.hostname === "localhost")
  ? "http://127.0.0.1:8000"
  : "";


// =====================================================
// 1a. CANVAS: the whiteboard. Python decides WHERE, these functions only draw.
// =====================================================

// every time the board is wiped this number goes up, so drawings still waiting
// to appear on the OLD board know they must not appear on the new one
let boardId = 0;

// empty the whiteboard and go back to text-only mode
function resetCanvas() {
  boardId = boardId + 1;
  canvas.innerHTML = "";
  screenBox.classList.remove("drawing");
}

// draw one box (rectangle + label). The numbers x, y, w, h come from diagram.py
function drawBox(shape) {
  const g = document.createElementNS(SVG_NS, "g");       // g = a group: box and label move together
  g.setAttribute("class", "shape");                      // the "shape" CSS class makes it pop in
  g.dataset.x = shape.x;                                 // remember the place, so a later "update" can find this box
  g.dataset.y = shape.y;

  const rect = document.createElementNS(SVG_NS, "rect");
  rect.setAttribute("x", shape.x);
  rect.setAttribute("y", shape.y);
  rect.setAttribute("width", shape.w);
  rect.setAttribute("height", shape.h);
  rect.setAttribute("rx", 10);                           // rounded corners

  const label = document.createElementNS(SVG_NS, "text");
  label.setAttribute("x", shape.x + shape.w / 2);        // middle of the box
  label.setAttribute("y", shape.y + shape.h / 2);
  label.setAttribute("text-anchor", "middle");           // center the text left-right
  label.setAttribute("dominant-baseline", "central");    // center the text up-down
  label.textContent = shape.label;

  g.appendChild(rect);
  g.appendChild(label);
  canvas.appendChild(g);
}

// draw one arrow: a line plus two short lines that make the arrow head
function drawArrow(shape) {
  const g = document.createElementNS(SVG_NS, "g");
  g.setAttribute("class", "shape");
  const head = 14;                                       // length of the arrow head
  const path = document.createElementNS(SVG_NS, "path");
  path.setAttribute("d",
    "M " + shape.x1 + " " + shape.y +                    // M = move the pen to the start
    " L " + shape.x2 + " " + shape.y +                   // L = draw a line to the tip
    " M " + (shape.x2 - head) + " " + (shape.y - 9) +    // move to the top of the head
    " L " + shape.x2 + " " + shape.y +                   // line to the tip
    " L " + (shape.x2 - head) + " " + (shape.y + 9));    // line to the bottom of the head
  g.appendChild(path);
  canvas.appendChild(g);
}

// draw one curved arrow (used by cycles): a curve plus two short lines for the arrow head
function drawCurve(shape) {
  const g = document.createElementNS(SVG_NS, "g");
  g.setAttribute("class", "shape");
  const path = document.createElementNS(SVG_NS, "path");
  path.setAttribute("d",
    "M " + shape.x1 + " " + shape.y1 +                   // M = move the pen to the start
    " Q " + shape.qx + " " + shape.qy +                  // Q = curve, bending toward this point...
    " " + shape.x2 + " " + shape.y2 +                    // ...and ending at the tip
    " M " + shape.h1x + " " + shape.h1y +                // arrow head, one side
    " L " + shape.x2 + " " + shape.y2 +                  // to the tip
    " L " + shape.h2x + " " + shape.h2y);                // arrow head, other side
  g.appendChild(path);
  canvas.appendChild(g);
}

// draw one row cell: a box with square corners, its value, and its index number below
function drawCell(shape) {
  const g = document.createElementNS(SVG_NS, "g");
  g.setAttribute("class", "shape");
  g.dataset.x = shape.x;                              // remember the place, so a later "update" can find this cell
  g.dataset.y = shape.y;

  const rect = document.createElementNS(SVG_NS, "rect");
  rect.setAttribute("x", shape.x);
  rect.setAttribute("y", shape.y);
  rect.setAttribute("width", shape.w);
  rect.setAttribute("height", shape.h);               // no rounded corners, so cells join neatly

  const label = document.createElementNS(SVG_NS, "text");
  label.setAttribute("x", shape.x + shape.w / 2);
  label.setAttribute("y", shape.y + shape.h / 2);
  label.setAttribute("text-anchor", "middle");
  label.setAttribute("dominant-baseline", "central");
  label.textContent = shape.label;

  g.appendChild(rect);
  g.appendChild(label);

  if (shape.index !== null) {                         // index number only when Python sent one
    const index = document.createElementNS(SVG_NS, "text");
    index.setAttribute("class", "index");             // small grey number under the cell
    index.setAttribute("x", shape.x + shape.w / 2);
    index.setAttribute("y", shape.y + shape.h + 20);
    index.setAttribute("text-anchor", "middle");
    index.textContent = shape.index;
    g.appendChild(index);
  }
  canvas.appendChild(g);
}

// draw one picture (a PNG). Python gave the file name, the position and the size
function drawPicture(image) {
  const g = document.createElementNS(SVG_NS, "g");
  g.setAttribute("class", "shape");                      // same pop-in animation as the boxes
  const pic = document.createElementNS(SVG_NS, "image");
  pic.setAttribute("href", image.file);                  // for example images/sun.png
  pic.setAttribute("x", image.x);
  pic.setAttribute("y", image.y);
  pic.setAttribute("width", image.size);
  pic.setAttribute("height", image.size);
  g.appendChild(pic);
  canvas.appendChild(g);
  return g;                                              // the caller keeps it, to remove it later
}

// fade a picture out and take it away (when its sentence ends)
function removePicture(g, board) {
  if (board !== boardId) return;                         // the board was wiped already: picture is gone
  g.classList.add("leaving");                            // CSS fades it out
  setTimeout(function () {
    if (board !== boardId) return;
    g.remove();
    if (canvas.children.length === 0) {
      screenBox.classList.remove("drawing");             // nothing left on the board: back to big text
    }
  }, 300);
}

// change the text of ONE box or cell that is already on the board (nothing else is redrawn)
function updateShape(shape) {
  let target = null;
  canvas.querySelectorAll("g.shape").forEach(function (g) {
    if (g.dataset.x === String(shape.x) && g.dataset.y === String(shape.y)) target = g;   // same place = same item
  });
  if (!target) return;                                   // that item is not on the board: do nothing
  const label = target.querySelector("text:not(.index)");   // the value, not the small index number
  const rect = target.querySelector("rect");
  if (!label || !rect) return;
  label.style.transition = "opacity 0.25s";
  rect.style.transition = "fill 0.3s";
  label.style.opacity = "0";                             // the old value fades out
  rect.style.fill = "#ffe08a";                           // the box lights up (yellow) while it changes
  setTimeout(function () {
    label.textContent = shape.label;                     // swap the text while it is invisible
    label.style.opacity = "1";                           // the new value fades in
  }, 250);
  setTimeout(function () {
    rect.style.fill = "";                                // back to the normal color
  }, 1200);
}

// light up ONE box or cell: a glowing amber ring floats just outside it (only one ring at a time; the item itself is not changed)
function highlightShape(shape) {
  canvas.querySelectorAll("rect.hl-ring").forEach(function (r) { r.remove(); });   // the old ring goes away first
  let target = null;
  canvas.querySelectorAll("g.shape").forEach(function (g) {
    if (g.dataset.x === String(shape.x) && g.dataset.y === String(shape.y)) target = g;   // same place = same item
  });
  if (!target) return;                                   // that item is not on the board: do nothing
  const rect = target.querySelector("rect");
  if (!rect) return;
  const gap = 6;                                         // the ring sits this far outside the item
  const ring = document.createElementNS(SVG_NS, "rect");
  ring.setAttribute("class", "hl-ring");                 // not inside a .shape, so the normal shape style does not touch it
  ring.setAttribute("x", Number(rect.getAttribute("x")) - gap);
  ring.setAttribute("y", Number(rect.getAttribute("y")) - gap);
  ring.setAttribute("width", Number(rect.getAttribute("width")) + gap * 2);
  ring.setAttribute("height", Number(rect.getAttribute("height")) + gap * 2);
  ring.setAttribute("rx", 14);                           // rounded corners
  ring.style.fill = "none";                              // no tint: a tint made the blue box look grey
  ring.style.stroke = "#ff9f1c";                         // amber: stands out from the blue boxes and the navy outlines
  ring.style.strokeWidth = "4px";
  ring.style.pointerEvents = "none";                     // the ring never blocks clicks
  ring.style.transformBox = "fill-box";                  // scale around the ring's own center, not the canvas corner
  ring.style.transformOrigin = "center";
  ring.style.filter = "drop-shadow(0 0 6px rgba(255, 159, 28, 0.9))";   // soft glow
  canvas.appendChild(ring);                              // added last = drawn on top of neighbouring cells
  ring.animate([{ opacity: 0, transform: "scale(0.9)" }, { opacity: 1, transform: "scale(1)" }],
               { duration: 250, easing: "ease-out" });   // it pops in softly
  ring.animate([{ opacity: 1 }, { opacity: 0.45 }, { opacity: 1 }],
               { duration: 800, delay: 250, iterations: 2 });   // then breathes twice and stays steady
}

// fade the ring away (called when the sentence that pointed at the item has ended)
function clearHighlight() {
  canvas.querySelectorAll("rect.hl-ring").forEach(function (ring) {
    const fade = ring.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: "forwards" });
    fade.onfinish = function () { ring.remove(); };
  });
}

// fade out ONE box or cell that is on the board (used when a row is replaced by a row of another size)
function removeShape(shape) {
  canvas.querySelectorAll("rect.hl-ring").forEach(function (r) { r.remove(); });   // a ring must not be left floating over removed cells
  canvas.querySelectorAll("g.shape").forEach(function (g) {
    if (g.dataset.x === String(shape.x) && g.dataset.y === String(shape.y)) {
      g.classList.add("leaving");                        // CSS fades it out
      const board = boardId;
      setTimeout(function () {
        if (board === boardId) g.remove();
      }, 300);
    }
  });
}

// draw a list of shapes one by one (so a stack builds up like books)
function drawShapes(allShapes, run) {
  const board = boardId;                              // remember which board these shapes belong to
  allShapes.filter(function (s) { return s.kind === "remove"; }).forEach(function (shape) {
    removeShape(shape);                               // removals happen at once, they do not wait in the queue
  });
  const shapes = allShapes.filter(function (s) { return s.kind !== "remove"; });
  if (shapes.length === 0) return;                    // nothing to draw in this sentence
  const step = shapes[0].kind === "cell" ? (shapes.length > 8 ? 90 : 200) : 400; // row cells appear faster, a big grid faster still
  const startDelay = allShapes.length > shapes.length ? 350 : 0;   // new cells wait until the old ones have faded
  shapes.forEach(function (shape, i) {
    setTimeout(function () {
      if (run !== currentRun || board !== boardId) return;   // new lesson or wiped board: don't draw
      if (shape.kind === "arrow") {
        drawArrow(shape);
      } else if (shape.kind === "update") {
        updateShape(shape);
      } else if (shape.kind === "highlight") {
        highlightShape(shape);
      } else if (shape.kind === "curve") {
        drawCurve(shape);
      } else if (shape.kind === "cell") {
        drawCell(shape);
      } else {
        drawBox(shape);
      }
    }, startDelay + i * step);
  });
}


// =====================================================
// 1b. ROBOT: blinking eyes and a talking mouth
// =====================================================
const eyeLeft = document.getElementById("eye-left");
const eyeRight = document.getElementById("eye-right");
const mouth = document.getElementById("mouth");
const armRight = document.getElementById("arm-right");
const bulb = document.getElementById("bulb");

// thinking: the bulb on the head glows while we wait for the server
function startThinking() {
  bulb.classList.add("glow");
}
function stopThinking() {
  bulb.classList.remove("glow");
}

// blink: squash both eyes for a moment, then open them
function blink() {
  eyeLeft.classList.add("blink");
  eyeRight.classList.add("blink");
  setTimeout(function () {
    eyeLeft.classList.remove("blink");
    eyeRight.classList.remove("blink");
  }, 150);
}

// blink forever, at a random gap of 2.5 to 5.5 seconds
function scheduleBlink() {
  setTimeout(function () {
    blink();
    scheduleBlink();                    // plan the next blink
  }, 2500 + Math.random() * 3000);
}
scheduleBlink();

// talking: the mouth opens by a random amount every 140 ms
let mouthTimer = null;                  // the repeating mouth movement
let talkStopTimer = null;               // stops talking after a set time (chat replies)

function startTalking(duration) {
  stopTalking();                        // clear any earlier talking first
  armRight.classList.add("up");         // the arm points at the screen while he talks
  mouthTimer = setInterval(function () {
    mouth.setAttribute("ry", 3 + Math.random() * 8);   // ry = how open the mouth is
  }, 140);
  if (duration) {                       // chat replies: stop after this many ms
    talkStopTimer = setTimeout(stopTalking, duration);
  }
}

function stopTalking() {
  clearInterval(mouthTimer);
  clearTimeout(talkStopTimer);
  mouth.setAttribute("ry", 2.5);        // back to a closed mouth
  armRight.classList.remove("up");      // the arm goes back down
}


// =====================================================
// 1c. VOICE: the robot speaks with the browser's own voice (free, no API)
// =====================================================
let voice = null;                       // the voice we picked

// choose a male, non-Indian English voice, in this order:
// 1. a "Natural" male voice (Edge)  2. any male English voice (Chrome / Windows)  3. any non-Indian English voice  4. anything English
// (the browser does not tell the gender, so male voices are found by their names)
const MALE_NAMES = ["Guy", "Christopher", "Eric", "Roger", "Andrew", "Brian", "Davis", "Steffan", "Ryan",
                    "Thomas", "Liam", "William", "Mitchell", "David", "Mark", "George", "Male"];   // best first
function pickVoice() {
  const all = window.speechSynthesis.getVoices();
  function isEnglish(v) { return v.lang.startsWith("en"); }
  function isIndian(v) { return /en[-_]IN/i.test(v.lang) || v.name.includes("India"); }
  function isNatural(v) { return v.name.includes("Natural"); }
  function isMale(v) {
    return MALE_NAMES.some(function (n) { return new RegExp("\\b" + n + "\\b").test(v.name); });
  }
  function rank(v) { return MALE_NAMES.findIndex(function (n) { return new RegExp("\\b" + n + "\\b").test(v.name); }); }
  const good = all.filter(function (v) { return isEnglish(v) && !isIndian(v); });   // English, but never Indian
  const males = good.filter(isMale).sort(function (a, b) { return rank(a) - rank(b); });   // best name first
  voice = males.find(isNatural)                          // 1. a Natural male voice
       || males[0]                                       // 2. any male voice
       || good.find(isNatural)                           // 3. a Natural voice (may be female: no male found)
       || good[0]                                        // 4. any non-Indian English voice
       || all.find(isEnglish)                            // 5. last resort: any English voice
       || null;
  if (voice) {
    console.log("Robot voice:", voice.name, isMale(voice) ? "(male)" : "(NO male voice found, using this one)");   // F12 > Console
  }
}
if ("speechSynthesis" in window) {
  pickVoice();
  window.speechSynthesis.onvoiceschanged = pickVoice;   // Chrome loads the voice list a bit late
}

// stop any speech that is still going
function stopSpeaking() {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

// speak one sentence. The mouth moves exactly while the voice speaks.
// onDone(true) runs when the voice finished, onDone(false) if there is no voice.
function speak(sentence, onDone) {
  if (!("speechSynthesis" in window)) {
    onDone(false);
    return;
  }
  window.speechSynthesis.cancel();      // never talk over an older sentence
  const u = new SpeechSynthesisUtterance(sentence);
  if (voice) {
    u.voice = voice;
    u.lang = voice.lang;
  } else {
    u.lang = "en-US";
  }
  u.onstart = function () { startTalking(); };                    // voice began: mouth starts
  u.onend = function () { stopTalking(); onDone(true); };         // voice ended: mouth stops
  u.onerror = function () { stopTalking(); onDone(false); };
  window.speechSynthesis.speak(u);
}


// =====================================================
// 2. PLAYERS: two ways to show sentences on the screen
// =====================================================
let timer = null;                       // timer used by playLines
let currentRun = 0;                     // id of the lesson now playing (new lesson = new id)

// 2a. playLines: simple, one sentence every 2 seconds (for "Thinking..." and errors)
function playLines(list) {
  clearInterval(timer);                 // stop the previous lesson first
  stopTalking();                        // a new message: the robot stops talking
  stopSpeaking();                       // ...and the voice stops too
  stopThinking();                       // sendQuestion turns the glow on again right after this
  currentRun = currentRun + 1;          // this also stops any playBeats lesson
  resetCanvas();                        // wipe the whiteboard
  text.className = "";                  // remove any old style
  let current = 0;
  text.textContent = list[current];     // show the first line right away
  current = current + 1;

  timer = setInterval(function () {
    if (current >= list.length) {       // no more lines: stop
      clearInterval(timer);
      return;
    }
    text.textContent = list[current];
    current = current + 1;
  }, 2000);
}

// 2b. playBeats: plays the director's plan, each beat in its own style
function playBeats(beats) {
  clearInterval(timer);
  stopThinking();                       // the lesson starts: the bulb stops glowing
  currentRun = currentRun + 1;          // new lesson id
  beats.forEach(function (b) {          // load the pictures early, so they pop in without a delay
    if (b.image) {
      new Image().src = b.image.file;
    }
  });
  resetCanvas();                        // start with an empty whiteboard
  monitor.classList.add("big");         // screen grows while the lesson plays
  text.className = "";
  text.textContent = "";                // empty screen while it grows
  const run = currentRun;
  setTimeout(function () {
    showBeat(beats, 0, run);            // start the first beat after the screen has grown
  }, 700);                              // growing takes 0.6 s, so wait a little more
}

// shows beat number i, then waits its duration, then shows the next one
function showBeat(beats, i, run) {
  if (run !== currentRun) return;       // a newer lesson started: stop this one
  if (i >= beats.length) {              // no more beats: lesson is done
    monitor.classList.remove("big");    // screen goes back to normal size
    resetCanvas();                      // whiteboard is wiped at the end of the lesson
    stopTalking();                      // robot closes its mouth
    text.className = "";                // remove the style
    text.textContent = "";              // clear the last sentence from the screen
    return;
  }

  const beat = beats[i];

  let picture = null;                   // this sentence's picture (if any), kept to remove it later
  let pictureBoard = 0;                 // the board it sits on
  if (beat.clear) {
    resetCanvas();                      // board was full: wipe it and start a fresh one
  }
  if (beat.shapes.length > 0 || beat.image) {
    screenBox.classList.add("drawing"); // first drawing: whiteboard on top, small caption below
  }
  if (beat.image) {
    picture = drawPicture(beat.image);  // the picture pops in at the middle of the board
    pictureBoard = boardId;
  }
  drawShapes(beat.shapes, run);         // draw this sentence's boxes on the whiteboard

  text.className = "";                  // remove the old style
  void text.offsetWidth;                // trick: lets the browser restart the animation

  if (beat.style === "typewriter") {
    typeText(beat.text, run);           // typewriter is done by JS
  } else {
    text.textContent = beat.text;       // fade and pop are done by CSS classes
    text.classList.add(beat.style);
  }

  // move to the next beat only once (the voice or the safety timer, whichever comes first)
  let moved = false;
  function next() {
    if (moved) return;
    moved = true;
    if (picture) {
      removePicture(picture, pictureBoard);   // the picture fades out when its sentence ends
    }
    clearHighlight();                         // the ring fades out too: its sentence is over
    showBeat(beats, i + 1, run);
  }

  // the voice speaks the sentence; when it ends, wait half a second, then the next beat
  speak(beat.text, function (spoke) {
    if (spoke) {
      setTimeout(next, 500);
    } else {
      // no voice available: the old way, a timed mouth and a fixed duration
      startTalking(Math.min(beat.text.length * 60, beat.duration - 300));
      setTimeout(next, beat.duration);
    }
  });

  // safety: if the voice never says "I ended", move on anyway
  setTimeout(next, beat.duration + 8000);
}

// typewriter style: letters appear one by one
function typeText(sentence, run) {
  text.textContent = "";
  let n = 0;
  const typer = setInterval(function () {
    if (run !== currentRun || n >= sentence.length) {
      clearInterval(typer);             // stop when finished or a new lesson started
      return;
    }
    n = n + 1;
    text.textContent = sentence.slice(0, n);   // first n letters
  }, 50);
}


// =====================================================
// 3. OVERLAY: the big question box (open / close)
// =====================================================
const overlay = document.querySelector(".overlay");
const askButton = document.getElementById("ask-btn");
const bigQuestion = document.getElementById("big-question");
const sendButton = document.getElementById("send-btn");
const closeButton = document.getElementById("close-btn");
const charCount = document.getElementById("char-count");

// Counter + Send button: runs every time the text changes
function updateCount() {
  const n = bigQuestion.value.length;
  charCount.textContent = n + " / 200";
  charCount.classList.toggle("warn", n >= 180);            // red near the limit
  sendButton.disabled = bigQuestion.value.trim() === "";   // empty box = Send is greyed out
}
bigQuestion.addEventListener("input", updateCount);

// Ask button: show the overlay and put the cursor in the box
askButton.addEventListener("click", function () {
  overlay.classList.remove("hidden");
  bigQuestion.focus();
});

// Close: X button, or a click on the dark area outside the card
closeButton.addEventListener("click", function () {
  overlay.classList.add("hidden");
});
overlay.addEventListener("click", function (event) {
  if (event.target === overlay) {          // only the dark area, not the card
    overlay.classList.add("hidden");
  }
});

// Chips: click one and its text goes into the box
document.querySelectorAll(".chip").forEach(function (chip) {
  chip.addEventListener("click", function () {
    bigQuestion.value = chip.textContent;
    updateCount();
    bigQuestion.focus();
  });
});

// Esc key: hide the overlay
document.addEventListener("keydown", function (event) {
  if (event.key === "Escape") {
    overlay.classList.add("hidden");
  }
});


// =====================================================
// 4. SEND: take the typed question, ask the server, play the reply
// =====================================================
async function sendQuestion() {
  const q = bigQuestion.value.trim();   // trim removes spaces at both ends
  if (q === "") return;                 // empty question: do nothing
  bigQuestion.value = "";
  updateCount();                        // reset the counter and grey out Send
  overlay.classList.add("hidden");
  playLines(["Thinking..."]);           // shown while we wait for the server
  startThinking();                      // the bulb glows until the answer arrives

  try {
    // ask the server; encodeURIComponent makes the question safe for an address
    const response = await fetch(
      API + "/lesson?question=" + encodeURIComponent(q)
    );
    const data = await response.json(); // turn the JSON text into a JS object
    if (data.mode === "lesson" && data.beats) {
      playBeats(data.beats);            // lesson: play the director's plan
    } else {
      clearInterval(timer);             // stop anything still running
      stopThinking();                   // a chat reply also ends the thinking
      currentRun = currentRun + 1;
      text.className = "";
      monitor.classList.remove("big");  // chat stays at normal size
      text.textContent = data.lines.join(" ");   // chat: plain text, no animation
      speak(text.textContent, function (spoke) {
        if (!spoke) {                   // no voice: fall back to a timed mouth
          startTalking(1500 + text.textContent.length * 40);
        }
      });
    }
  } catch (error) {
    // server off or broken: show a message instead of crashing
    playLines(["Could not reach the server.", "Is it running?"]);
  }
}

sendButton.addEventListener("click", sendQuestion);

// Enter sends, Shift+Enter keeps the default new line
bigQuestion.addEventListener("keydown", function (event) {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();             // stops the new line from being added
    sendQuestion();
  }
});
