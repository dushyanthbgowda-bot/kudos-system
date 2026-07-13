const recipient = document.querySelector("#recipient");
const message = document.querySelector("#message");
const form = document.querySelector("#kudos-form");
const statusBox = document.querySelector("#status");
const feed = document.querySelector("#feed");
const more = document.querySelector("#more");
let page = 1;

async function loadUsers() {
  const response = await fetch("/api/users");
  const users = await response.json();
  recipient.innerHTML = '<option value="">Select a colleague</option>' +
    users.map(u => `<option value="${u.id}">${u.name}</option>`).join("");
}

function escapeHtml(value) {
  const node = document.createElement("div");
  node.textContent = value;
  return node.innerHTML;
}

async function loadFeed(reset = false) {
  if (reset) { page = 1; feed.innerHTML = ""; }
  const response = await fetch(`/api/kudos?page=${page}&per_page=10`);
  const data = await response.json();
  for (const item of data.items) {
    const article = document.createElement("article");
    article.className = "kudos";
    article.innerHTML = `<strong>${escapeHtml(item.sender.name)} → ${escapeHtml(item.recipient.name)}</strong>
      <p>${escapeHtml(item.message)}</p><div class="meta">${new Date(item.created_at).toLocaleString()}</div>
      ${window.IS_ADMIN ? `<div class="admin"><button class="secondary" data-hide="${item.id}">Hide</button> <button class="secondary" data-delete="${item.id}">Delete</button></div>` : ""}`;
    feed.appendChild(article);
  }
  more.hidden = page >= data.pages;
}

message.addEventListener("input", () => document.querySelector("#count").textContent = message.value.length);

form.addEventListener("submit", async event => {
  event.preventDefault();
  statusBox.className = "";
  const response = await fetch("/api/kudos", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({recipient_id: Number(recipient.value), message: message.value})
  });
  const data = await response.json();
  if (!response.ok) { statusBox.textContent = data.error; statusBox.className = "error"; return; }
  form.reset(); document.querySelector("#count").textContent = "0";
  statusBox.textContent = "Kudos sent!"; statusBox.className = "success";
  await loadFeed(true);
});

feed.addEventListener("click", async event => {
  const hideId = event.target.dataset.hide;
  const deleteId = event.target.dataset.delete;
  if (hideId) {
    const reason = prompt("Reason for hiding this kudos:");
    if (!reason) return;
    await fetch(`/api/admin/kudos/${hideId}/visibility`, {method:"PATCH", headers:{"Content-Type":"application/json"}, body:JSON.stringify({is_visible:false, reason})});
    await loadFeed(true);
  }
  if (deleteId && confirm("Permanently delete this kudos?")) {
    await fetch(`/api/admin/kudos/${deleteId}`, {method:"DELETE"});
    await loadFeed(true);
  }
});

more.addEventListener("click", async () => { page += 1; await loadFeed(); });
loadUsers();
loadFeed();
