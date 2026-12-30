/* ================= GENERAL FUNCTIONS ================= */

// Redirect function for cards
function goToPage(page) {
  window.location.href = page;
}

document.addEventListener("DOMContentLoaded", () => {
  // Load Gmail-style instant account switcher popover
  if (!window.__solivanaSwitcherLoaded && !window.location.pathname.toLowerCase().includes("login")) {
    const swScript = document.createElement("script");
    swScript.src = "/static/js/account-switcher.js?v=1";
    document.body.appendChild(swScript);
  }

  // Load unified floating pill navigation shell on all inner pages
  if (!window.__solivanaShellLoaded) {
    const shellScript = document.createElement("script");
    shellScript.src = "/static/js/solivana-shell.js?v=11";
    document.body.appendChild(shellScript);
  }

  // Load floating Saathi AI pop-up widget across portal pages
  if (!window.__saathiWidgetLoaded && !window.location.pathname.toLowerCase().includes("chatbot") && !window.location.pathname.toLowerCase().includes("login")) {
    const widgetScript = document.createElement("script");
    widgetScript.src = "/static/js/saathi-widget.js?v=12";
    document.body.appendChild(widgetScript);
  }

  // Chat buttons open floating Saathi popup (or fallback to chatbot.html)
  document.querySelectorAll(".chat-btn").forEach(btn => {
    btn.addEventListener("click", (e) => {
      if (typeof window.openSaathiPopup === "function") {
        e.preventDefault();
        window.openSaathiPopup();
      } else if (!window.location.pathname.toLowerCase().includes("chatbot")) {
        e.preventDefault();
        const tryOpen = setInterval(() => {
          if (typeof window.openSaathiPopup === "function") {
            clearInterval(tryOpen);
            window.openSaathiPopup();
          }
        }, 50);
        setTimeout(() => { clearInterval(tryOpen); window.location.href = "chatbot.html"; }, 600);
      }
    });
  });

  // Mobile Navbar Toggle
  const navToggle = document.getElementById("navToggle");
  const navLeft = document.querySelector(".navbar-left") || document.querySelector(".nav-left");
  if (navToggle && navLeft) {
    navToggle.addEventListener("click", () => {
      navLeft.classList.toggle("active");
    });
  }

  // Instant Live Search Filter on Cards
  const searchInput = document.getElementById("mainSearchInput") || document.querySelector(".search-input");
  const cards = document.querySelectorAll(".card-container .card");
  const noResultsBox = document.getElementById("noResultsBox");

  if (searchInput && cards.length > 0) {
    searchInput.addEventListener("input", (e) => {
      const term = e.target.value.toLowerCase().trim();
      let matchedCount = 0;

      cards.forEach(card => {
        const title = card.querySelector("h3")?.textContent.toLowerCase() || "";
        const desc = card.querySelector("p")?.textContent.toLowerCase() || "";
        if (title.includes(term) || desc.includes(term)) {
          card.style.display = "block";
          matchedCount++;
        } else {
          card.style.display = "none";
        }
      });

      if (noResultsBox) {
        noResultsBox.style.display = (matchedCount === 0 && term !== "") ? "block" : "none";
      }
    });
  }
});

// Mood Check-in Handler
function selectMood(moodType, btn) {
  document.querySelectorAll(".mood-pill-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");

  const toast = document.getElementById("moodToast");
  if (!toast) return;

  const messages = {
    great: "Glad you're feeling energized today. It's a great moment to reflect or build a calm routine that sticks.",
    calm: "Steady and calm is a good place to be. Keep protecting the small habits that help you stay grounded.",
    okay: "Feeling neutral is completely fine — taking the day one step at a time is more than enough.",
    stressed: "It sounds like a lot is on your mind right now. A short breathing exercise or quiet soundscape can help ease the tension.",
    help: "You don't have to carry this alone. SOL is here to talk things through, or you can connect with a campus therapist."
  };

  toast.innerHTML = (messages[moodType] || "Thank you for checking in!") + 
    ' <a href="chatbot.html" onclick="if(window.openSaathiPopup){event.preventDefault();window.openSaathiPopup();}" style="color:#E07A5F;font-weight:bold;margin-left:8px;text-decoration:underline;">Talk with SOL →</a>';
  toast.style.display = "block";

  // Persist daily mood check-ins locally for privacy-first reflection
  try {
    const history = JSON.parse(localStorage.getItem("solivanaMoodHistory") || "[]");
    history.push({ mood: moodType, date: new Date().toISOString() });
    const recent = history.slice(-30);
    localStorage.setItem("solivanaMoodHistory", JSON.stringify(recent));
    const uniqueDays = new Set(recent.map(entry => entry.date.slice(0, 10))).size;
    if (uniqueDays > 1) {
      const note = document.createElement("div");
      note.style.cssText = "font-size:0.78rem;color:#475569;margin-top:6px;";
      note.textContent = `You've checked in on ${uniqueDays} day(s) recently (saved privately on this device).`;
      toast.appendChild(note);
    }
  } catch (err) {
    // Ignore storage errors (e.g., private browsing)
  }
}

/* ================= LOGIN PAGE ================= */
const loginForm = document.getElementById("loginForm");
if (loginForm) {
  loginForm.addEventListener("submit", function(e) {
    e.preventDefault();

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    if (email && password) {
      window.location.href = "index.html";
    } else {
      alert("Please enter email and password!");
    }
  });
}

/* ================= MEDITATION / SLEEP / E-BOOK AUDIO ================= */
function toggleSingleAudio(id) {
  const audio = document.getElementById(id);
  if (!audio) return;
  if (audio.paused) {
    document.querySelectorAll("audio").forEach(a => {
      if (a !== audio) a.pause();
    });
    audio.play().catch(() => {});
  } else {
    audio.pause();
  }
}

function playSound(id) {
  toggleSingleAudio(id);
}

function playSleepSound(id) {
  toggleSingleAudio(id);
}

function playAudio(id) {
  toggleSingleAudio(id);
}

function showTip() {
  const tips = [
    "Avoid caffeine 4–6 hours before sleep.",
    "Maintain a consistent sleep and wake schedule—even on weekends.",
    "Reduce bright screen time 30 minutes before bed.",
    "Try 4-7-8 or box breathing before sleeping.",
    "Keep your bedroom cool, quiet, and dim.",
    "Write tomorrow's to-do list on paper so your mind can rest."
  ];
  const randomTip = tips[Math.floor(Math.random() * tips.length)];
  alert("💡 Sleep Tip: " + randomTip);
}

/* ================= PODCAST PAGE ================= */
if (document.querySelector(".podcast-container")) {
  document.addEventListener("DOMContentLoaded", () => {
    console.log("Podcast Page Loaded ✅");
  });
}


/* ================= JOURNAL PAGE ================= */
const folderList = document.getElementById("folderList");
const noteTitle = document.getElementById("noteTitle");
const noteContent = document.getElementById("noteContent");

if (folderList && noteTitle && noteContent) {

  let folders = JSON.parse(localStorage.getItem("journalFolders")) || {};
  let currentFolder = null;
  let currentNote = null;

  // Render folders and notes
  function renderFolders() {
    folderList.innerHTML = "";
    Object.keys(folders).forEach(folderName => {
      const folderDiv = document.createElement("div");
      folderDiv.classList.add("folder");

      // Folder header with delete button
      const folderHeader = document.createElement("div");
      folderHeader.style.display = "flex";
      folderHeader.style.justifyContent = "space-between";
      folderHeader.style.alignItems = "center";

      const title = document.createElement("h3");
      title.textContent = folderName;
      folderHeader.appendChild(title);

      const deleteBtn = document.createElement("button");
      deleteBtn.textContent = "🗑️";
      deleteBtn.style.background = "#ff4d4d";
      deleteBtn.style.border = "none";
      deleteBtn.style.borderRadius = "5px";
      deleteBtn.style.color = "white";
      deleteBtn.style.cursor = "pointer";
      deleteBtn.style.padding = "2px 8px";
      deleteBtn.onclick = (e) => {
        e.stopPropagation(); // Prevent selecting folder
        if (confirm(`Delete folder "${folderName}"?`)) {
          delete folders[folderName];
          if (currentFolder === folderName) {
            currentFolder = null;
            currentNote = null;
            noteTitle.value = "";
            noteContent.value = "";
          }
          renderFolders();
        }
      };
      folderHeader.appendChild(deleteBtn);

      folderDiv.appendChild(folderHeader);

      // Add notes buttons
      folders[folderName].forEach((note, index) => {
        const noteBtn = document.createElement("button");
        noteBtn.textContent = note.title || "Untitled Note";
        noteBtn.onclick = () => loadNote(folderName, index);
        folderDiv.appendChild(noteBtn);
      });

      folderList.appendChild(folderDiv);
    });

    localStorage.setItem("journalFolders", JSON.stringify(folders));
  }

  // Create new folder
  const newFolderBtn = document.getElementById("newFolderBtn");
  if (newFolderBtn) {
    newFolderBtn.addEventListener("click", () => {
      const folderName = prompt("Enter folder name:");
      if (folderName && !folders[folderName]) {
        folders[folderName] = [];
        renderFolders();
      }
    });
  }

  // Create new note
  const newNoteBtn = document.getElementById("newNoteBtn");
  if (newNoteBtn) {
    newNoteBtn.addEventListener("click", () => {
      if (!currentFolder) {
        alert("Please create/select a folder first!");
        return;
      }
      const newNote = { title: "Untitled", content: "" };
      folders[currentFolder].push(newNote);
      currentNote = folders[currentFolder].length - 1;
      loadNote(currentFolder, currentNote);
      renderFolders();
    });
  }

  // Load a note
  function loadNote(folderName, noteIndex) {
    currentFolder = folderName;
    currentNote = noteIndex;
    const note = folders[folderName][noteIndex];
    noteTitle.value = note.title;
    noteContent.value = note.content;
  }

  // Save note
  const saveNoteBtn = document.getElementById("saveNoteBtn");
  if (saveNoteBtn) {
    saveNoteBtn.addEventListener("click", () => {
      if (currentFolder !== null && currentNote !== null) {
        folders[currentFolder][currentNote] = {
          title: noteTitle.value,
          content: noteContent.value
        };
        renderFolders();
        alert("Note saved ✅");
      } else {
        alert("Please create/select a note first!");
      }
    });
  }

  // Initial render
  renderFolders();
}


//blog
console.log("Blog page loaded successfully!");
