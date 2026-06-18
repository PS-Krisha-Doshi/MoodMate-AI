import os
import sys
from contextlib import asynccontextmanager
from typing import Dict, List, Any
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contextlib import AsyncExitStack

# Import agent functionalities
from agent_fun import process_single_turn_api

from typing import Optional

# Define request/response models
class ChatRequest(BaseModel):
    message: str
    history: List[Dict[str, Any]] = []

class ReflectionLog(BaseModel):
    modified: bool
    original_answer: str
    corrected_answer: Optional[str] = None
    explanation: str

class ChatResponse(BaseModel):
    answer: str
    tools_called: List[Dict[str, Any]]
    history: List[Dict[str, Any]]
    reflection: Optional[ReflectionLog] = None

# Global server process parameters
SERVER_SCRIPT = os.path.join(os.path.dirname(__file__), "server_fun.py")

# Async Exit Stack to manage the lifecycle of the stdio MCP connection
stack = AsyncExitStack()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize the MCP Client connection
    print(f"Starting MCP server at: {SERVER_SCRIPT}")
    try:
        stdio = await stack.enter_async_context(
            stdio_client(StdioServerParameters(command=sys.executable, args=[SERVER_SCRIPT]))
        )
        r_in, w_out = stdio
        session = await stack.enter_async_context(ClientSession(r_in, w_out))
        await session.initialize()
        app.state.session = session
        print("MCP connection initialized successfully.")
    except Exception as e:
        print(f"FAILED to initialize MCP server: {e}")
        # Run in a degraded fallback mode if server fails to start
        app.state.session = None

    yield

    # Shutdown: Clean up connection stack
    print("Shutting down MCP connection...")
    await stack.aclose()
    print("Shutdown complete.")

app = FastAPI(lifespan=lifespan)

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest):
    session = app.state.session
    if not session:
        raise HTTPException(status_code=500, detail="MCP backend session is not active")
    
    try:
        result = await process_single_turn_api(
            user_input=payload.message,
            history=payload.history,
            session=session
        )
        return ChatResponse(
            answer=result["answer"],
            tools_called=result["tools_called"],
            history=result["history"],
            reflection=result.get("reflection")
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Mount static files (will hold index.html, style.css, script.js)
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
