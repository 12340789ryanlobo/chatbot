import streamlit as st, random, string, requests

# --- Title ---
st.title("Hangman Chatbot")

# --- Online words (cached). Fallback if offline. ---
URLS = [
    "https://raw.githubusercontent.com/first20hours/google-10000-english/master/20k.txt",
    "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt",
]
FALLBACK = ["python","streamlit","hangman","variable","function","keyboard","random","search","network","binary"]

@st.cache_data(show_spinner=False)
def load_words(min_len=4, max_len=10, cap=5000):
    for u in URLS:
        try:
            r = requests.get(u, timeout=8); r.raise_for_status()
            words = [w.strip() for w in r.text.splitlines() if w.strip().isalpha()]
            words = [w.upper() for w in words if min_len <= len(w) <= max_len]
            if words:
                random.shuffle(words); return words[:cap]
        except Exception: pass
    return [w.upper() for w in FALLBACK if min_len <= len(w) <= max_len]

WORDS = load_words()

# --- State ---
ss = st.session_state
if "word" not in ss: ss.word = random.choice(WORDS)
if "guessed" not in ss: ss.guessed = set()
if "history" not in ss: ss.history = []

# Quick reset up top
if st.button("New Word 🔄", type="secondary"):
    ss.word, ss.guessed, ss.history = random.choice(WORDS), set(), []
    st.rerun()

# --- Helpers ---
norm  = lambda s: "".join(ch for ch in s if ch.isalpha() or ch in " -").upper()
board = lambda w,g: " ".join(c if (c in " -" or c.upper() in g) else "_" for c in w)
won   = lambda w,g: set(ch for ch in w if ch.isalpha()).issubset({x.upper() for x in g})

def host_reply(msg: str):
    disp = board(ss.word, ss.guessed)
    gl = ", ".join(sorted({x.upper() for x in ss.guessed})) or "—"
    if won(ss.word, ss.guessed):
        return f"{msg}\n\n```text\n{disp}\n```\nGuessed: {gl}\n\n**Answer:** {ss.word}"
    return f"{msg}\n\n```text\n{disp}\n```\nGuessed: {gl}"

# --- Render history ---
for m in ss.history:
    with st.chat_message(m["role"]): st.markdown(m["content"])

# --- Initial assistant line ---
if not ss.history:
    ai = host_reply("Welcome! Guess a letter or the full word.")
    ss.history.append({"role":"assistant","content":ai})
    st.chat_message("assistant").markdown(ai)

# --- Handle guesses ---
if user := st.chat_input("Your guess:"):
    st.chat_message("user").markdown(user)
    ss.history.append({"role":"user","content":user})

    g = norm(user)
    result = "Please enter a letter or a word."
    if g:
        if len(g) == 1:
            if g in {x.upper() for x in ss.guessed}:
                result = f"You already tried **{g}**."
            else:
                ss.guessed.add(g)
                if g in ss.word:
                    # 🔑 If this letter completes the word, celebrate now (not later)
                    if won(ss.word, ss.guessed):
                        result = "🎉 Correct! You solved it!"
                    else:
                        result = f"**{g}** is in the word! 🎯"
                else:
                    result = f"**{g}** is not in the word."
        else:
            if g == norm(ss.word):
                ss.guessed |= {c for c in ss.word if c.isalpha()}
                result = "🎉 Correct! You solved it!"
            else:
                result = "Not quite. Try again."

    ai = host_reply(result)
    st.chat_message("assistant").markdown(ai)
    ss.history.append({"role":"assistant","content":ai})

    # Inline "Play Again" button when solved
    if won(ss.word, ss.guessed):
        if st.button("Play Again 🎮"):
            ss.word, ss.guessed, ss.history = random.choice(WORDS), set(), []
            st.rerun()
