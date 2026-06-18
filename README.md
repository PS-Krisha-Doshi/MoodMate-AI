# Weekend Wizard — Agentic MCP Companion

Weekend Wizard is an agentic AI assistant built using the Model Context Protocol (MCP), FastAPI, and Ollama. The system demonstrates a complete agentic workflow capable of understanding user requests, selecting and executing tools, observing results, performing self-review, and generating accurate responses.

The project integrates multiple external services through MCP tools and showcases a practical implementation of tool-augmented AI agents using a local Large Language Model (LLM).

---

## Architecture

```text
+--------------------------------------------------------+
|                    Web UI Frontend                     |
|              (HTML, CSS, JavaScript)                   |
+---------------------------+----------------------------+
                            |
                            | HTTP API
                            v
+---------------------------+----------------------------+
|                    FastAPI Backend                     |
|                        (app.py)                        |
+---------------------------+----------------------------+
                            |
                            | Async Request Processing
                            v
+---------------------------+----------------------------+
|                    MCP Client Agent                    |
|                    (agent_fun.py)                      |
+-----------+----------------+----------------+----------+
            |                |                |
            | MCP            | LLM            | Reflection
            v                v                v
      +-----------+    +-----------+    +-----------+
      | MCP Server|    |  Ollama   |    | Reflexion |
      |server_fun |    | Mistral7B |    |  Review   |
      +-----------+    +-----------+    +-----------+
```

---

## Key Features

* MCP-based tool orchestration
* Local LLM execution using Ollama (Mistral 7B)
* Dynamic tool selection based on user intent
* FastAPI-powered web interface
* Agentic workflow implementation
* Self-correction using a Reflexion step
* Real-time API integrations
* Structured tool execution logging

---

## Agentic Workflow

The system follows the complete agent lifecycle:

### 1. Perceive

The agent receives user input and conversational context.

### 2. Decide

The LLM determines which tools should be invoked to satisfy the request.

### 3. Act

Selected MCP tools are executed through the MCP server.

### 4. Observe

Tool responses are collected and transformed into structured outputs.

### 5. Reflect

The generated response is reviewed against:

* User request
* Raw tool results
* Completeness requirements

If issues are detected, a corrected response is generated.

### 6. Respond

The verified answer is returned to the user.

---

## Available MCP Tools

| Tool          | Description                                         |
| ------------- | --------------------------------------------------- |
| get_weather   | Fetches current weather conditions using Open-Meteo |
| book_recs     | Retrieves book recommendations from Open Library    |
| random_joke   | Returns a safe joke from JokeAPI                    |
| random_dog    | Returns a random dog image URL                      |
| random_cat    | Returns a random cat image URL                      |
| get_advice    | Retrieves random advice                             |
| get_riddle    | Returns a random riddle and answer                  |
| number_trivia | Generates interesting number facts                  |
| trivia        | Provides interactive trivia questions               |

---

## Project Structure

```text
weekend-wizard/
│
├── app.py
├── agent_fun.py
├── server_fun.py
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── README.md
└── requirements.txt
```

---

## Technology Stack

### Backend

* Python
* FastAPI
* MCP (Model Context Protocol)
* Uvicorn

### AI Layer

* Ollama
* Mistral 7B

### APIs

* Open-Meteo
* Open Library
* JokeAPI
* Dog CEO API
* TheCatAPI
* Open Trivia DB
* AdviceSlip API

### Frontend

* HTML
* CSS
* JavaScript

---

## Installation

### Prerequisites

* Python 3.10+
* Ollama installed locally

### Install Dependencies

```bash
pip install fastapi uvicorn requests mcp pydantic ollama
```

### Pull Model

```bash
ollama pull mistral:7b
```

### Run Application

```bash
python app.py
```

Application URL:

```text
http://127.0.0.1:8000
```

---

## Running the CLI Agent

```bash
python agent_fun.py
```

Example Queries:

* Plan a cozy Saturday in New York at (40.7128, -74.0060)
* Tell me a joke
* Give me a trivia question
* Show me a dog picture
* Recommend mystery books

---

## Reflection (Reflexion) Layer

Before returning a response, the system performs an automated self-review process.

The Reflexion layer evaluates:

* Accuracy of generated content
* Completeness of the response
* Consistency with tool outputs
* Missing information or placeholders

If discrepancies are identified, the response is automatically corrected before being presented to the user.

---

## Future Enhancements

* User preference memory
* Multi-agent orchestration
* Additional MCP tools
* Docker deployment
* Cloud-hosted deployment
* Voice interaction support

