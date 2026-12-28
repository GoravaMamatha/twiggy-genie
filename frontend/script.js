// ======================================
// TWIGGY GENIE FRONTEND
// ======================================
const API_BASE_URL = (
    window.TWIGGY_API_URL || "http://127.0.0.1:8002"
).replace(/\/$/, "");

let accessToken = sessionStorage.getItem("access_token");
let chatHistory = [];


// ======================================
// HELPER: API ERROR HANDLING
// ======================================

async function getErrorMessage(response) {
    try {
        const data = await response.json();

        if (typeof data.detail === "string") {
            return data.detail;
        }

        return JSON.stringify(data.detail || data);
    } catch {
        return "Something went wrong. Please try again.";
    }
}

// ======================================
// CHECK BACKEND AVAILABILITY
// ======================================

async function checkApiHealth() {
    const maxAttempts = 8;

    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
        try {
            const response = await fetch(
                `${API_BASE_URL}/health`
            );

            if (response.ok) {
                const data = await response.json();

                if (data.status === "healthy") {
                    return true;
                }
            }
        } catch (error) {
            console.log(
                `API connection attempt ${attempt} failed.`
            );
        }

        if (attempt < maxAttempts) {
            await new Promise(resolve => setTimeout(resolve, 5000));
        }
    }

    return false;
}
// ======================================
// SHOW LOGIN OR REGISTER
// ======================================

function showAuthForm(type) {
    const loginForm = document.getElementById("loginForm");
    const registerForm = document.getElementById("registerForm");

    const loginTab = document.getElementById("loginTab");
    const registerTab = document.getElementById("registerTab");

    document.getElementById("authMessage").textContent = "";

    if (type === "login") {
        loginForm.classList.remove("hidden");
        registerForm.classList.add("hidden");

        loginTab.classList.add("active");
        registerTab.classList.remove("active");
    } else {
        registerForm.classList.remove("hidden");
        loginForm.classList.add("hidden");

        registerTab.classList.add("active");
        loginTab.classList.remove("active");
    }
}


// ======================================
// DISPLAY CHAT AFTER LOGIN
// ======================================

function showChat(userName = "User") {
    document.getElementById("authSection").classList.add("hidden");

    document.getElementById("chatSection").classList.remove("hidden");

    document.getElementById("userGreeting").textContent =
        `Hello, ${userName}!`;

    document.getElementById("authMessage").textContent = "";
}


// ======================================
// USER LOGIN
// ======================================

document.getElementById("loginForm").addEventListener(
    "submit",
    async function (event) {

        event.preventDefault();

        const email = document.getElementById("loginEmail").value.trim();
        const password = document.getElementById("loginPassword").value;

        const message = document.getElementById("authMessage");
        const button = this.querySelector("button[type='submit']");

        button.disabled = true;
        button.textContent = "Logging in...";
        message.textContent = "";

        try {
            message.textContent = "Connecting to Twiggy Genie server...";

            const isApiReady = await checkApiHealth();

            if (!isApiReady) {
                throw new Error(
                    "The server is taking longer than expected to start. Please try again in a moment."
                );
            }

            message.textContent = "";
            const response = await fetch(
                `${API_BASE_URL}/api/auth/login`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        email: email,
                        password: password
                    })
                }
            );

            if (!response.ok) {
                throw new Error(await getErrorMessage(response));
            }

            const data = await response.json();

            accessToken = data.access_token;

            sessionStorage.setItem("access_token", accessToken);

            // Retrieve the user's name for the greeting.
            let userName = "User";

            try {
                const profileResponse = await fetch(
                    `${API_BASE_URL}/api/auth/me`,
                    {
                        headers: {
                            "Authorization": `Bearer ${accessToken}`
                        }
                    }
                );

                if (profileResponse.ok) {
                    const profile = await profileResponse.json();
                    userName = profile.name || "User";
                }
            } catch (error) {
                console.log("Could not load user profile:", error);
            }

            showChat(userName);

        } catch (error) {
            message.textContent = error.message;
        } finally {
            button.disabled = false;
            button.textContent = "Login";
        }
    }
);


// ======================================
// USER REGISTRATION
// ======================================

document.getElementById("registerForm").addEventListener(
    "submit",
    async function (event) {

        event.preventDefault();

        const message = document.getElementById("authMessage");
        const button = this.querySelector("button[type='submit']");

        const allergensText =
            document.getElementById("registerAllergens").value.trim();

        const allergens = allergensText
            ? allergensText.split(",").map(item => item.trim()).filter(Boolean)
            : [];

        const userData = {
            name: document.getElementById("registerName").value.trim(),

            email: document.getElementById("registerEmail").value.trim(),

            password: document.getElementById("registerPassword").value,

            address: document.getElementById("registerAddress").value.trim(),

            city: document.getElementById("registerCity").value.trim(),

            diet: document.getElementById("registerDiet").value,

            allergens: allergens,

            budget: Number(
                document.getElementById("registerBudget").value
            )
        };

        button.disabled = true;
        button.textContent = "Creating account...";
        message.textContent = "";

        try {
            message.textContent = "Connecting to Twiggy Genie server...";

            const isApiReady = await checkApiHealth();

            if (!isApiReady) {
                throw new Error(
                    "The server is taking longer than expected to start. Please try again in a moment."
                );
            }

            message.textContent = "";
            // Create user account.
            const response = await fetch(
                `${API_BASE_URL}/api/auth/register`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(userData)
                }
            );

            if (!response.ok) {
                throw new Error(await getErrorMessage(response));
            }

            // Automatically log in after successful registration.
            const loginResponse = await fetch(
                `${API_BASE_URL}/api/auth/login`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        email: userData.email,
                        password: userData.password
                    })
                }
            );

            if (!loginResponse.ok) {
                throw new Error(
                    "Account created successfully. Please log in."
                );
            }

            const loginData = await loginResponse.json();

            accessToken = loginData.access_token;

            sessionStorage.setItem("access_token", accessToken);

            showChat(userData.name);

        } catch (error) {
            message.textContent = error.message;
        } finally {
            button.disabled = false;
            button.textContent = "Create Account";
        }
    }
);


// ======================================
// ADD MESSAGE TO CHAT
// ======================================


function addMessage(text, sender) {

    const chatMessages = document.getElementById("chatMessages");

    const messageDiv = document.createElement("div");

    messageDiv.classList.add("message");

    const avatar = document.createElement("div");
    avatar.classList.add("avatar");

    const content = document.createElement("div");
    content.classList.add("message-content");

    content.textContent = text;
    content.style.whiteSpace = "pre-wrap";

    if (sender === "user") {
        messageDiv.classList.add("user-message");
        avatar.textContent = "👤";
    } else {
        messageDiv.classList.add("genie-message");
        avatar.textContent = "🧞";
    }

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);

    chatMessages.appendChild(messageDiv);

    // Save conversation history
    if (typeof chatHistory !== "undefined") {
        chatHistory.push({
            role: sender === "user" ? "user" : "model",
            text: text
        });
    }

    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addToolActivity(messageDiv, tool, status) {

    const activityBox = messageDiv.querySelector(".tool-activity");

    const toolNames = {
        search_restaurants: "Searching restaurants",
        get_menu: "Checking restaurant menu",
        add_to_cart: "Updating your cart",
        view_cart: "Reviewing your cart",
        preview_order: "Preparing order preview",
        place_order: "Processing confirmed order",
        track_order: "Checking order status",
        cancel_order: "Processing cancellation"
    };

    const labels = {
        running: "In progress...",
        completed: "Completed",
        error: "Could not complete"
    };

    const line = document.createElement("div");
    line.classList.add("tool-activity-line");

    const toolLabel = document.createElement("span");
    toolLabel.textContent = toolNames[tool] || "Using " + tool;

    const statusLabel = document.createElement("span");
    statusLabel.textContent = labels[status] || status;

    line.appendChild(toolLabel);
    line.appendChild(statusLabel);

    activityBox.appendChild(line);

    document.getElementById("chatMessages").scrollTop =
        document.getElementById("chatMessages").scrollHeight;
}
// ======================================
// SEND MESSAGE TO GEMINI
// ======================================

async function sendMessage(messageText = null) {

    const input = document.getElementById("userInput");

    const sendButton = document.getElementById("sendButton");

    const message = messageText || input.value.trim();

    if (!message) {
        return;
    }

    if (!accessToken) {
        alert("Please log in before chatting.");
        logout();
        return;
    }

    if (sendButton.disabled) {
        return;
    }

    addMessage(message, "user");

    input.value = "";

    sendButton.disabled = true;
    sendButton.textContent = "Sending...";

    const chatMessages = document.getElementById("chatMessages");

    const typing = document.createElement("div");

    typing.classList.add("typing-indicator");
    typing.textContent = "🧞 Genie is thinking...";

    chatMessages.appendChild(typing);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/chat/stream`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${accessToken}`
                },
                body: JSON.stringify({
                    message: message,
                    history: chatHistory
                })
            }
            );

        if (response.status === 401) {
            throw new Error("Your login session has expired. Please log in again.");
        }

        if (!response.ok) {
            throw new Error(await getErrorMessage(response));
        }

        if (!response.body) {
            throw new Error("Streaming is not supported by this browser.");
        }

        const messageDiv = document.createElement("div");
        messageDiv.classList.add("message", "genie-message");

        const avatar = document.createElement("div");
        avatar.classList.add("avatar");
        avatar.textContent = "🧞";

        const content = document.createElement("div");
        content.classList.add("message-content");

        const activityBox = document.createElement("div");
        activityBox.classList.add("tool-activity");

        const replyContent = document.createElement("div");
        replyContent.style.whiteSpace = "pre-wrap";

        content.appendChild(activityBox);
        content.appendChild(replyContent);

        messageDiv.appendChild(avatar);
        messageDiv.appendChild(content);
        chatMessages.appendChild(messageDiv);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let buffer = "";
        let reply = "";

        function processEvent(eventText) {
            let eventName = "message";
            let dataText = "";

            for (const line of eventText.split("\n")) {
                if (line.startsWith("event:")) {
                    eventName = line.slice(6).trim();
                } else if (line.startsWith("data:")) {
                    dataText += line.slice(5).trim();
                }
            }

            if (!dataText) return;

            const eventData = JSON.parse(dataText);

            if (eventName === "trace") {
                addToolActivity(
                    messageDiv,
                    eventData.tool,
                    eventData.status
                );
            } else if (eventName === "reply") {
                reply = eventData.reply || "";
                replyContent.textContent = reply;
            } else if (eventName === "error") {
                throw new Error(eventData.message || "Streaming failed.");
            }
        }

        while (true) {
            const { value, done } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            const events = buffer.split("\n\n");
            buffer = events.pop();

            for (const eventText of events) {
                processEvent(eventText);
            }
        }

        buffer += decoder.decode();

        if (buffer.trim()) {
            processEvent(buffer);
        }

        if (!reply) {
            throw new Error("Genie did not return a response.");
        }

        chatHistory.push({
            role: "user",
            text: message
        });

        chatHistory.push({
            role: "model",
            text: reply
        });

    } catch (error) {
        addMessage(`Error: ${error.message}`, "model");

        if (error.message.includes("login session has expired")) {
            logout();
        }

    } finally {
        typing.remove();
        sendButton.disabled = false;
        sendButton.textContent = "Send";
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}
// ======================================
// SUGGESTION BUTTONS
// ======================================

function sendSuggestion(suggestion) {
    sendMessage(suggestion);
}


// ======================================
// LOGOUT
// ======================================

function logout() {

    sessionStorage.removeItem("access_token");

    accessToken = null;

    chatHistory = [];

    document.getElementById("chatSection").classList.add("hidden");

    document.getElementById("authSection").classList.remove("hidden");

    document.getElementById("loginForm").reset();

    document.getElementById("registerForm").reset();

    document.getElementById("chatMessages").innerHTML = `
        <div class="message genie-message">
            <div class="avatar">🧞</div>
            <div class="message-content">
                Hello! Welcome to Twiggy Genie! 👋
                <br><br>
                What would you like to eat today?
            </div>
        </div>
    `;

    showAuthForm("login");
}


// ======================================
// ENTER KEY TO SEND MESSAGE
// ======================================

document.getElementById("userInput").addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {
            event.preventDefault();
            sendMessage();
        }
    }
);


// ======================================
// INITIAL PAGE LOAD
// ======================================

async function initializeApp() {
    if (!accessToken) {
        showAuthForm("login");
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/auth/me`,
            {
                headers: {
                    "Authorization": `Bearer ${accessToken}`
                }
            }
        );

        if (!response.ok) {
            logout();
            return;
        }

        const profile = await response.json();
        showChat(profile.name || "User");

    } catch (error) {
        console.error("Could not verify login:", error);
        showAuthForm("login");
    }
}

initializeApp();