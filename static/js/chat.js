async function sendMessage(movement) {

    const input = document.querySelector("input");
    const chatArea = document.querySelector(".chat-area");

    const message = input.value.trim();

    if (!message) return;

    // USER MESSAGE

    const userDiv = document.createElement("div");

    userDiv.className = "message user-message";
    userDiv.innerText = message;

    chatArea.appendChild(userDiv);

    input.value = "";

    // SEND TO FLASK

    const response = await fetch("/chat", {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            message: message,
            movement: movement
        })
    });

    const data = await response.json();

    // AI MESSAGE

    const aiDiv = document.createElement("div");

    aiDiv.className = "message ai-message";
    aiDiv.innerText = data.reply;

    chatArea.appendChild(aiDiv);

    // AUTO SCROLL

    chatArea.scrollTop = chatArea.scrollHeight;
}