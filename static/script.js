let chatHistory = [];

const chatForm = document.getElementById('chat-form');
const userInput = document.getElementById('user-input');
const messagesArea = document.getElementById('messages-area');
const clearChatBtn = document.getElementById('clear-chat');
const logsContainer = document.getElementById('logs-container');

// Suggestions trigger
function useSuggestion(text) {
    userInput.value = text;
    userInput.focus();
}

// Clear chat history
clearChatBtn.addEventListener('click', () => {
    chatHistory = [];
    messagesArea.innerHTML = `
        <div class="message system-msg welcome-card">
            <div class="avatar">🧙‍♂️</div>
            <div class="content">
                <h2>Hello, I'm the Weekend Wizard!</h2>
                <p>I orchestrate multiple APIs to tailor the perfect weekend experience for you. You can ask me to do things like:</p>
                <ul class="suggestions">
                    <li onclick="useSuggestion('Give me a riddle of the day and a number fact!')">
                        🧩 Get a riddle of the day and a random number fact
                    </li>
                    <li onclick="useSuggestion('Give me a cat photo and a funny joke!')">
                        🐱 Get a cat photo and a joke
                    </li>
                    <li onclick="useSuggestion('Find me sci-fi book recommendations and some random advice.')">
                        📚 Get sci-fi books and a random piece of advice
                    </li>
                    <li onclick="useSuggestion('Give me a riddle to solve, some advice, and a trivia question.')">
                        🧠 Get a riddle, advice, and a trivia question
                    </li>
                </ul>
            </div>
        </div>
    `;
    logsContainer.innerHTML = `<div class="log-placeholder">No tools triggered yet. Type a request!</div>`;
    resetToolIndicators();
});

// Handle form submit
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const message = userInput.value.trim();
    if (!message) return;

    // Display user message
    appendMessage('user', message);
    userInput.value = '';

    // Create typing indicator
    const loader = appendLoader();

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, history: chatHistory })
        });

        if (!response.ok) {
            throw new Error('Server returned an error');
        }

        const data = await response.json();
        
        // Remove loader
        loader.remove();

        // Update history
        chatHistory = data.history;

        // Process triggered tools (animate sidebar indicators and add logs)
        if (data.tools_called && data.tools_called.length > 0) {
            await animateToolsAndLogs(data.tools_called);
        }

        // Log the reflection verification
        if (data.reflection) {
            logReflection(data.reflection);
        }

        // Display assistant message
        appendMessage('assistant', data.answer, data.tools_called);

    } catch (err) {
        loader.remove();
        appendMessage('system', `⚠️ Error: Could not connect to Weekend Wizard. Check if the server is running. (${err.message})`);
    }
});

// Reset all sidebar tool indicators to idle
function resetToolIndicators() {
    document.querySelectorAll('.tool-item').forEach(el => {
        el.className = 'tool-item';
    });
}

// Animate tools in sidebar and output logs
async function animateToolsAndLogs(tools) {
    // Clear placeholder log if present
    const placeholder = logsContainer.querySelector('.log-placeholder');
    if (placeholder) placeholder.remove();

    resetToolIndicators();

    for (const tool of tools) {
        const toolEl = document.getElementById(`tool-${tool.name}`);
        if (toolEl) {
            // Blink calling state
            toolEl.classList.add('calling');
            await sleep(400);
            toolEl.classList.remove('calling');
            toolEl.classList.add('active');
        }

        // Add to execution logs panel
        const logEntry = document.createElement('div');
        logEntry.className = 'log-entry';
        
        const timestamp = new Date().toLocaleTimeString();
        logEntry.innerHTML = `
            <div class="log-header">[${timestamp}] ${tool.name}</div>
            <div class="log-body">${JSON.stringify(tool.result, null, 2)}</div>
        `;
        logsContainer.appendChild(logEntry);
        logsContainer.scrollTop = logsContainer.scrollHeight;
    }
}

// Helper to create typing loader
function appendLoader() {
    const loaderDiv = document.createElement('div');
    loaderDiv.className = 'message system-msg';
    loaderDiv.innerHTML = `
        <div class="avatar">🧙‍♂️</div>
        <div class="content">
            <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    messagesArea.appendChild(loaderDiv);
    messagesArea.scrollTop = messagesArea.scrollHeight;
    return loaderDiv;
}

// Append message (User, Assistant, System)
function appendMessage(role, text, tools = []) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role === 'user' ? 'user-msg' : 'system-msg'}`;

    const avatar = role === 'user' ? '👤' : '🧙‍♂️';
    
    // Clean assistant markdown title/headers if any
    let formattedText = text;
    if (role === 'assistant') {
        formattedText = text.replace(/Here's your Weekend Wizard update!\n/gi, '');
    }

    let innerContent = `<div class="avatar">${avatar}</div><div class="content">${escapeHtml(formattedText)}`;

    // If there are tool outputs, attach their custom interactive cards inside the message bubble
    if (tools && tools.length > 0) {
        tools.forEach(tool => {
            const cardHtml = getToolCardHtml(tool);
            if (cardHtml) {
                innerContent += cardHtml;
            }
        });
    }

    innerContent += `</div>`;
    msgDiv.innerHTML = innerContent;
    messagesArea.appendChild(msgDiv);
    messagesArea.scrollTop = messagesArea.scrollHeight;

    // Apply any dynamic listeners (e.g. trivia multiple choice clicks)
    bindTriviaClicks(msgDiv);
}

// Generate custom HTML card designs for tool outputs
function getToolCardHtml(tool) {
    const res = tool.result;
    if (res.error) {
        return `<div class="widget-card error-widget"><strong>Error calling ${tool.name}:</strong> ${res.error}</div>`;
    }

    switch (tool.name) {
        case 'get_weather':
            return `
                <div class="widget-card weather-widget">
                    <div class="weather-header">
                        <span class="weather-title">📍 Weather Conditions</span>
                        <span class="weather-pill" style="background: #2563eb;">${res.timezone || 'Auto'}</span>
                    </div>
                    <div class="weather-stats">
                        <span class="weather-pill">🌡️ Temperature: <strong>${res.temperature_2m}°C</strong></span>
                        <span class="weather-pill">🌡️ Apparent: <strong>${res.apparent_temperature}°C</strong></span>
                        <span class="weather-pill">💧 Humidity: <strong>${res.relative_humidity_2m}%</strong></span>
                        <span class="weather-pill">💨 Wind: <strong>${res.wind_speed_10m} km/h</strong></span>
                        <span class="weather-pill" style="border: 1px solid rgba(255,255,255,0.2);">🌤️ ${res.description || 'Forecast'}</span>
                    </div>
                </div>
            `;

        case 'book_recs':
            let booksList = '';
            if (res.results && res.results.length > 0) {
                res.results.forEach(b => {
                    booksList += `
                        <div class="book-item">
                            <div>
                                <span class="book-title">📘 ${escapeHtml(b.title)}</span>
                                <span class="book-author">by ${escapeHtml(b.author)}</span>
                            </div>
                            <span class="weather-pill">${b.year ? b.year : 'N/A'}</span>
                        </div>
                    `;
                });
            } else {
                booksList = '<div style="font-size: 0.8rem; color: var(--text-dark);">No recommendations found.</div>';
            }
            return `
                <div class="widget-card book-widget">
                    <div class="book-topic">Shelf: Topic "${escapeHtml(res.topic)}"</div>
                    ${booksList}
                </div>
            `;

        case 'random_joke':
            return `
                <div class="widget-card" style="border-left: 3px solid #f59e0b; background: rgba(245, 158, 11, 0.05);">
                    <div style="font-size: 0.75rem; color: #f59e0b; font-weight: bold; margin-bottom: 0.25rem;">😄 RANDOM JOKE</div>
                    <p style="font-style: italic; font-size: 0.9rem;">"${escapeHtml(res.joke)}"</p>
                </div>
            `;

        case 'random_dog':
        case 'random_cat':
            const label = tool.name === 'random_dog' ? '🐶 Dog Pic' : '🐱 Cat Pic';
            const imgUrl = res.image_url;
            return `
                <div class="widget-card media-widget">
                    <div style="font-size: 0.75rem; color: var(--primary); font-weight: bold; margin-bottom: 0.35rem;">${label}</div>
                    <img src="${imgUrl}" alt="Random animal picture" loading="lazy">
                </div>
            `;


        case 'get_riddle':
            const riddleId = 'riddle-' + Math.floor(Math.random() * 100000);
            return `
                <div class="widget-card" style="border-left: 3px solid #8b5cf6; background: rgba(139, 92, 246, 0.05);">
                    <div style="font-size: 0.75rem; color: #8b5cf6; font-weight: bold; margin-bottom: 0.25rem;">🧩 RIDDLE OF THE DAY</div>
                    <p style="font-size: 0.95rem; font-weight: 500; margin-bottom: 0.75rem;">"${escapeHtml(res.riddle)}"</p>
                    <button onclick="document.getElementById('${riddleId}').style.display='block'; this.style.display='none';" style="background: var(--primary); border: none; color: white; padding: 0.35rem 0.75rem; border-radius: 6px; font-size: 0.75rem; cursor: pointer; font-family: var(--font-heading); font-weight: 600; transition: var(--transition);">🕵️‍♂️ Reveal Answer</button>
                    <p id="${riddleId}" style="display: none; font-size: 0.9rem; font-weight: bold; color: #10b981; margin-top: 0.5rem; animation: fadeIn 0.3s ease;">Answer: ${escapeHtml(res.answer)}</p>
                </div>
            `;

        case 'number_trivia':
            return `
                <div class="widget-card" style="border-left: 3px solid #db2777; background: rgba(219, 39, 119, 0.05);">
                    <div style="font-size: 0.75rem; color: #db2777; font-weight: bold; margin-bottom: 0.25rem;">🔢 NUMBER FACT</div>
                    <p style="font-size: 0.9rem; line-height: 1.4; color: #f3f4f6;">${escapeHtml(res.fact)}</p>
                </div>
            `;

        case 'get_advice':
            return `
                <div class="widget-card" style="border-left: 3px solid #10b981; background: rgba(16, 185, 129, 0.05);">
                    <div style="font-size: 0.75rem; color: #10b981; font-weight: bold; margin-bottom: 0.25rem;">💡 PIECE OF WISDOM</div>
                    <p style="font-size: 0.9rem; line-height: 1.4;">"${escapeHtml(res.advice)}"</p>
                </div>
            `;

        case 'trivia':
            let optionsHtml = '';
            res.options.forEach(opt => {
                optionsHtml += `<div class="trivia-option" data-correct="${opt === res.correct_answer}">${escapeHtml(opt)}</div>`;
            });
            return `
                <div class="widget-card trivia-widget">
                    <div class="trivia-cat">🧠 TRIVIA: ${escapeHtml(res.category)} (${escapeHtml(res.difficulty)})</div>
                    <div class="trivia-quest">${escapeHtml(res.question)}</div>
                    <div class="trivia-options-container">${optionsHtml}</div>
                </div>
            `;

        default:
            return '';
    }
}

// Bind event listeners to multiple choice options in trivia
function bindTriviaClicks(container) {
    const options = container.querySelectorAll('.trivia-option');
    options.forEach(option => {
        option.addEventListener('click', function() {
            // Find parent container to deactivate other options
            const parent = this.parentElement;
            if (parent.classList.contains('answered')) return; // Allow answering only once
            parent.classList.add('answered');

            const isCorrect = this.getAttribute('data-correct') === 'true';
            if (isCorrect) {
                this.classList.add('correct');
            } else {
                this.classList.add('wrong');
                // Highlight the correct one
                const correctOption = parent.querySelector('.trivia-option[data-correct="true"]');
                if (correctOption) correctOption.classList.add('correct');
            }
        });
    });
}

// Helpers
function escapeHtml(text) {
    if (!text) return '';
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// Log reflection self-reviews in the sidebar console logs
function logReflection(reflection) {
    if (!reflection) return;

    // Clear placeholder log if present
    const placeholder = logsContainer.querySelector('.log-placeholder');
    if (placeholder) placeholder.remove();

    const logEntry = document.createElement('div');
    logEntry.className = 'log-entry';
    logEntry.style.borderLeft = reflection.modified ? '2px solid #ef4444' : '2px solid #10b981';
    logEntry.style.paddingLeft = '0.4rem';
    logEntry.style.marginTop = '0.5rem';
    
    const timestamp = new Date().toLocaleTimeString();
    const status = reflection.modified ? '⚠️ REFLEXION OVERRIDE' : '✅ REFLEXION VERIFIED';
    
    logEntry.innerHTML = `
        <div class="log-header" style="color: ${reflection.modified ? '#ef4444' : '#10b981'}; font-weight: bold; font-family: monospace;">
            [${timestamp}] ${status}
        </div>
        <div class="log-body" style="color: #a7f3d0; font-family: monospace;">
            <strong>Analysis:</strong> ${escapeHtml(reflection.explanation)}<br/>
            <strong>Modified:</strong> ${reflection.modified}
        </div>
    `;
    logsContainer.appendChild(logEntry);
    logsContainer.scrollTop = logsContainer.scrollHeight;
}
