// =========================
// MODE & SESSION
// =========================

const mode = localStorage.getItem("mode") || "enroll";
let sessionCount = 1;

const modeEl = document.getElementById("modeIndicator");
const sessionEl = document.getElementById("sessionIndicator");

if(modeEl) modeEl.innerText = "Mode: " + mode;
if(sessionEl){
    sessionEl.innerText = 
        mode === "enroll"
        ? "Session: " + sessionCount + "/5"
        : "Authentication";
}


// =========================
// WORD BANK SYSTEM
// =========================

const wordBank = [
    "keystroke","dynamics","authentication","system","typing","security",
    "behavior","pattern","analysis","machine","learning","model",
    "accuracy","speed","keyboard","biometric","user","input",
    "data","feature","classification","algorithm","random","forest",
    "session","enroll","verify","access","control","identity"
];

// Generate 50 random words
let words = [];
for(let i=0;i<50;i++){
    words.push(wordBank[Math.floor(Math.random()*wordBank.length)]);
}

const text = words.join(" ");

const paragraphDiv = document.getElementById("paragraph");
paragraphDiv.innerHTML = "";

// Create spans
text.split("").forEach((char, i) => {
    const span = document.createElement("span");
    span.textContent = char;
    span.classList.add("char");

    if(i === 0) span.classList.add("current");

    paragraphDiv.appendChild(span);
});


// =========================
// VARIABLES
// =========================

const input = document.getElementById("input");
const timeDisplay = document.getElementById("time");
const liveWPM = document.getElementById("liveWPM");
const liveAccuracy = document.getElementById("liveAccuracy");

let startTime = null;
let timer = 60;
let interval = null;

let keyDownTimes = {};
let dwellTimes = [];
let flightTimes = [];
let lastKeyUp = null;


// =========================
// ANTI-CHEAT
// =========================

document.addEventListener("paste", e => e.preventDefault());
document.addEventListener("contextmenu", e => e.preventDefault());


// =========================
// TIMER
// =========================

input.addEventListener("focus", () => {
    if(!startTime){
        startTime = new Date();
        startTimer();
    }
});

function startTimer(){
    interval = setInterval(() => {
        timer--;
        if(timeDisplay) timeDisplay.innerText = timer;

        if(timer <= 0){
            clearInterval(interval);
            submitTest(true);
        }
    }, 1000);
}


// =========================
// KEY CONTROL
// =========================

input.addEventListener("keydown", e => {

    const inputText = input.value;
    const currentIndex = inputText.length;
    const expectedChar = text[currentIndex];

    // BACKSPACE CONTROL
    if(e.key === "Backspace"){
        if(inputText.endsWith(" ")){
            e.preventDefault();
        }
        return;
    }

    // SPACE CONTROL
    if(expectedChar === " "){
        if(e.key !== " "){
            e.preventDefault();
        }
    } else {
        if(e.key === " "){
            e.preventDefault();
        }
    }

    // TIMING
    const now = Date.now();
    keyDownTimes[e.key] = now;

    if(lastKeyUp !== null){
        flightTimes.push(now - lastKeyUp);
    }
});

input.addEventListener("keyup", e => {

    const now = Date.now();

    if(keyDownTimes[e.key]){
        dwellTimes.push(now - keyDownTimes[e.key]);
    }

    lastKeyUp = now;
});


// =========================
// LIVE TYPING FEEDBACK + FIXED METRICS
// =========================

input.addEventListener("input", () => {

    const inputText = input.value;
    const spans = paragraphDiv.querySelectorAll("span");

    let correct = 0;

    spans.forEach((span, i) => {

        const expected = span.textContent;
        const typed = inputText[i];

        span.classList.remove("correct","incorrect","pending","current");

        if(typed == null){
            span.classList.add("pending");
        }
        else if(typed === expected){
            span.classList.add("correct");
            correct++;
        }
        else{
            span.classList.add("incorrect");
        }

        if(i === inputText.length){
            span.classList.add("current");
        }
    });

    // =========================
    // ✅ CORRECT ACCURACY
    // =========================
    const accuracy = inputText.length > 0
        ? Math.round((correct / inputText.length) * 100)
        : 0;

    if(liveAccuracy) liveAccuracy.innerText = accuracy;

    // =========================
    // ✅ CORRECT WPM (STANDARD)
    // =========================
    if(startTime){
        const timeNow = (new Date() - startTime)/1000;

        const charsTyped = inputText.length;
        const wpm = Math.round((charsTyped / 5) / (timeNow / 60));

        if(liveWPM) liveWPM.innerText = isNaN(wpm) ? 0 : wpm;
    }
});


// =========================
// SUBMIT TEST
// =========================

function submitTest(auto=false){

    clearInterval(interval);

    const inputText = input.value;

    if(!auto && inputText.length < text.length){
        alert("Finish typing all words first!");
        return;
    }

    const endTime = new Date();
    const timeTaken = (endTime - startTime)/1000;

    const charsTyped = inputText.length;
    const wpm = Math.round((charsTyped / 5) / (timeTaken / 60));

    let correct = 0;
    for(let i=0;i<inputText.length;i++){
        if(inputText[i] === text[i]) correct++;
    }

    const accuracy = inputText.length > 0
        ? Math.round((correct / inputText.length) * 100)
        : 0;

    const errors = inputText.length - correct;

    const avg = arr => arr.length ? arr.reduce((a,b)=>a+b,0)/arr.length : 0;

    const dwell = Math.round(avg(dwellTimes));
    const flight = Math.round(avg(flightTimes));

    fetch("/submit",{
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({
            username: localStorage.getItem("username"),
            mode: mode,
            wpm, accuracy, errors, dwell, flight
        })
    })
    .then(res => res.json())
    .then(data => {

        if(data.error){
            alert(data.error);
            return;
        }

        localStorage.setItem("result", JSON.stringify(data));

        if(mode === "enroll"){
            sessionCount = data.session_count; // 🔥 from backend
            
        }

        window.location.href = "/result";
    })
    .catch(err => console.error(err));
}