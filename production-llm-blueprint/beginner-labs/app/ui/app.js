// The page calls the agent through /api/..., which nginx passes to the agent container.
const session = localStorage.getItem("session") || "web-" + Math.random().toString(36).slice(2, 10);
localStorage.setItem("session", session);

function add(who, text) {
  const p = document.createElement("p");
  p.className = who;
  const b = document.createElement("strong");
  b.textContent = who === "you" ? "You: " : "Agent: ";
  p.append(b, document.createTextNode(text));
  document.getElementById("log").append(p);
  p.scrollIntoView({ block: "end" });
}

async function checkStatus() {
  const list = document.getElementById("status");
  list.innerHTML = "";
  try {
    const res = await fetch("/api/health/deps");
    const deps = await res.json();
    for (const [name, dep] of Object.entries(deps)) {
      const li = document.createElement("li");
      li.className = dep.ok ? "ok" : "fail";
      li.textContent = `${dep.ok ? "OK" : "FAIL"}  ${name}: ${dep.detail}`;
      list.append(li);
    }
  } catch (err) {
    const li = document.createElement("li");
    li.className = "fail";
    li.textContent = "FAIL  agent: the UI cannot reach the agent (" + err + ")";
    list.append(li);
  }
}

async function loadHistory() {
  const res = await fetch("/api/history?session_id=" + encodeURIComponent(session));
  if (res.ok) for (const m of (await res.json()).messages) add(m.role === "user" ? "you" : "agent", m.content);
}

document.getElementById("chat").addEventListener("submit", async (event) => {
  event.preventDefault();
  const box = document.getElementById("message");
  const text = box.value.trim();
  if (!text) return;
  add("you", text);
  box.value = "";
  const button = document.getElementById("send");
  button.disabled = true;
  button.textContent = "Thinking...";
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: session, message: text }),
    });
    const body = await res.json();
    add("agent", res.ok ? body.reply : "(error) " + body.error);
  } catch (err) {
    add("agent", "(error) " + err);
  } finally {
    button.disabled = false;
    button.textContent = "Send";
  }
});

document.getElementById("recheck").addEventListener("click", checkStatus);
checkStatus();
loadHistory();
