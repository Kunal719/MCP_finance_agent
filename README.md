# MCP Hub – MCP-Powered Finance Agent

An asynchronous AI-powered finance agent built using the **Model Context Protocol (MCP)** and **LangGraph**. The project connects multiple local and remote MCP servers, dynamically discovers their tools, and enables an LLM to orchestrate financial operations through a unified interface.

## Overview

MCP Hub acts as a centralized MCP client that connects to multiple MCP servers using different transports. It dynamically discovers available tools and exposes them to a LangGraph-powered AI agent, enabling natural-language interaction with financial data.

The system integrates:

- **Local Budget MCP Server:** Communicates through STDIO and uses SQLite for data storage.
- **Remote Expense Tracker MCP Server:** Communicates through Streamable HTTP and uses Turso for data storage.
- **PostgreSQL Checkpointing:** Persists LangGraph conversation state across invocations and independent Python process restarts.

## Architecture

The system follows a layered architecture with separate responsibilities for agent orchestration, MCP communication, server execution, and state persistence.

```mermaid
flowchart TB
    USER["User"]

    subgraph AGENT["Finance Agent Layer"]
        FA["FinanceAgent"]
        LG["LangGraph Workflow"]
        LLM["OpenAI LLM"]
        TN["ToolNode"]
        ST["LangChain StructuredTools"]

        FA --> LG
        LG <--> LLM
        LG --> TN
        TN --> ST
    end

    subgraph HUB["MCP Hub Layer"]
        CM["ConnectionManager"]
        DM["DiscoveryManager"]
        EX["MCPExecutor"]

        CM <--> DM
        ST <--> EX
        CM --> EX
        DM --> ST
    end

    subgraph SERVERS["MCP Server Layer"]
        subgraph LOCAL["Local MCP Server"]
            BS["Budget MCP Server"]
            SQLITE[("SQLite")]
            BS <--> SQLITE
        end

        subgraph REMOTE["Remote MCP Server"]
            ES["Expense Tracker MCP Server"]
            TURSO[("Turso")]
            ES <--> TURSO
        end
    end

    subgraph PERSISTENCE["Persistence Layer"]
        CP["LangGraph Checkpointer"]
        PG[("PostgreSQL")]
        CP <--> PG
    end

    USER <--> FA

    EX <--> |"STDIO"| BS
    EX <--> |"Streamable HTTP"| ES

    LG <--> CP
```

### Architecture Components

| Component | Responsibility |
|---|---|
| FinanceAgent | Initializes and coordinates the agent and MCP infrastructure. |
| LangGraph Workflow | Manages the agent execution and reasoning cycle. |
| OpenAI LLM | Interprets user requests and determines when tools are needed. |
| ToolNode | Executes the tools selected by the agent, including independent tool calls. |
| StructuredTools | Adapts dynamically discovered MCP tools for LangChain integration. |
| ConnectionManager | Establishes and manages MCP server connections. |
| DiscoveryManager | Discovers available MCP tools, resources, and prompts. |
| MCPExecutor | Executes MCP tool calls against connected servers. |
| LangGraph Checkpointer | Saves and restores graph state using PostgreSQL. |

## Key Features

- **Custom MCP Hub:** Centralized management of multiple MCP server connections.
- **Multiple Transport Support:** Connects to MCP servers using STDIO and Streamable HTTP.
- **Dynamic Tool Discovery:** Discovers MCP tools at runtime instead of hardcoding available tools.
- **LLM-driven Orchestration:** Converts discovered MCP tools into LangChain StructuredTools for execution through LangGraph.
- **Parallel Tool Execution:** Supports execution of independent tool calls through LangGraph's ToolNode.
- **Controlled Retries:** Implements retry handling for eligible read-only operations with exponential backoff.
- **Asynchronous Architecture:** Uses Python asyncio for non-blocking server communication and execution.
- **Persistent Conversations:** Uses PostgreSQL-backed LangGraph checkpointing to preserve conversation state.
- **Thread Isolation:** Maintains independent conversation histories using unique thread IDs.

## MCP Server Integrations

### 1. Local Budget MCP Server

- **Transport:** STDIO
- **Database:** SQLite
- Provides budget creation, retrieval, updating, deletion, and analysis.
- Exposes MCP tools, resources, and prompts.
- Runs locally as a subprocess managed by the MCP Hub.

### 2. Remote Expense Tracker MCP Server

- **Transport:** Streamable HTTP
- **Database:** Turso
- Provides expense recording, expense listing, and expense summarization.
- Hosted using FastMCP Cloud.

**Remote MCP Server Repository:**  
https://github.com/Kunal719/test-remote-mcp-server

**Deployed MCP Endpoint:**  
https://successful-lime-worm.fastmcp.app/mcp/

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| MCP Framework | FastMCP |
| Agent Orchestration | LangGraph |
| LLM Integration | LangChain, OpenAI |
| MCP Communication | STDIO, Streamable HTTP |
| Local Database | SQLite |
| Remote Database | Turso |
| Checkpoint Storage | PostgreSQL |
| Asynchronous Execution | asyncio |
| Dependency Management | uv |

## Project Structure

```text
mcp-hub/
├── config/
│   └── servers.yaml
├── src/
│   └── mcp_hub/
│       ├── agent.py
│       ├── client/
│       ├── orchestration/
│       └── servers/
│           └── budget_server/
├── tests/
├── scripts/
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

## Setup and Installation

### Prerequisites

- Python 3.12+
- uv package manager
- OpenAI API key
- PostgreSQL database for checkpoint storage

### 1. Clone the repository

```bash
git clone https://github.com/Kunal719/MCP_Hub.git
cd MCP_Hub
```

### 2. Create the virtual environment

```bash
uv venv --python 3.12
source .venv/bin/activate
```

### 3. Install dependencies

```bash
uv sync --locked
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini
POSTGRES_URI=your_postgresql_connection_string
```

Never commit `.env` or expose API keys and database credentials.

### 5. Configure MCP servers

Configure the local and remote MCP servers in `config/servers.yaml`.

The local Budget MCP server uses STDIO, while the Expense Tracker MCP server connects through Streamable HTTP.

Ensure the local Budget MCP server's data directory exists and that the remote MCP endpoint is accessible.

### 6. Run tests

Run the test suite using:

```bash
uv run python -m unittest discover -s tests -v
```

Run individual checkpointing tests:

```bash
uv run python -m unittest tests.test_checkpoint_persistence -v

uv run python -m unittest tests.test_checkpoint_process_persistence -v

uv run python -m unittest tests.test_checkpoint_thread_isolation -v
```

## Checkpointing and Persistence Validation

PostgreSQL-backed LangGraph checkpointing has been validated through three integration tests:

| Test | Validation |
|---|---|
| Conversation Persistence | Conversation history is retained across multiple invocations using the same thread ID. |
| Process Persistence | Previously saved graph state is restored after the original Python process terminates and a new process starts. |
| Thread Isolation | Separate thread IDs maintain independent conversation histories. |

These tests validate persistent graph state and conversation isolation across sessions and process lifetimes.

## Project Goals

This project explores the practical implementation of MCP-based systems and agentic workflows, with an emphasis on:

- Dynamic tool discovery and execution.
- Multi-server MCP client architecture.
- Asynchronous communication and orchestration.
- Reliable agent execution and error handling.
- Persistent conversational state management.
- Integration of local and cloud-hosted MCP services.

---

**Author:** Kunal Srivastav

**Project:** MCP Hub – MCP-Powered Finance Agent