# Agent Training
An educational Python agent that uses a Groq-hosted language model to answer
questions with a small, guarded tool suite.
The agent:
- Sends user requests and tool schemas to a Groq chat model.
- Parses `Thought` and `Action` responses.
- Validates tool arguments with Pydantic models.
- Executes approved tools and sends their observations back to the model.
- Stops repeated or excessive tool activity instead of looping indefinitely.
## Available tools
| Tool | Purpose | Safeguards |
| --- | --- | --- |
| `safe_calculator` | Evaluates numeric expressions | AST allowlist permits arithmetic, unary operators, and a limited set of Python numeric operators |
| `sqlite_query_engine` | Queries the local business database | Read-only authorizer, allowed-table allowlist, and a 2-second progress timeout |
| `knowledge_search` | Searches Wikipedia and retrieves short extracts | 10-second HTTP timeouts and structured API error handling |
The SQLite database contains three seeded tables:
- `employees`
- `transactions`
- `inventory`
## Requirements
- Python 3.10 or newer
- A Groq API key
- Internet access for Wikipedia search and Groq model requests
## Setup
Clone the repository and create a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Create a `.env` file in the repository root:
```dotenv
GROQ_API_KEY=your_groq_api_key
```
Initialize the local SQLite database:
```bash
python -c "import sys; sys.path.insert(0, 'src'); from sqlite_database import initialize_database; initialize_database()"
```
This creates `mock_business.db` in the repository root and seeds it with example
employees, transactions, and inventory. The database file is ignored by Git.
## Running the agent
Set `user_input` in `src/__init__.py`, then run:
```bash
python src/__init__.py
```
Example requests:
```text
What is 17 * 4 + 23?
```
```text
List employees in Engineering and calculate their average salary.
```
```text
Which products have fewer than 20 units in inventory?
```
```text
Give a short overview of quantum computing.
```
The agent can combine tools when a question needs both local data and
calculation or external background knowledge.
## Agent behavior
`run_agent()` uses a maximum of eight tool executions per request. It rejects:
- Repeated consecutive actions.
- Two-step cyclical action patterns.
- Unknown tools.
- Arguments that do not match a tool's Pydantic schema.
- Responses that do not follow the required `Thought` / `Action` or
  `Thought` / `Final Answer` format.
Tool observations are converted to JSON and compressed to 1,500 characters before
they are sent back to the model. If a guardrail stops execution,
`AgentSafeguardError` includes the latest model response for diagnosis.
## Project structure
```text
.
├── agent_train.py          # Repository-level import and execution prototype
├── requirements.txt        # Python dependencies
└── src/
    ├── __init__.py         # Entry point; set user_input here
    ├── agent_training.py   # Groq loop, prompt, dispatcher, and loop safeguards
    ├── safe_calculator.py  # AST-based calculator tool
    ├── sqlite_database.py  # SQLite schema and seed data
    ├── sqlite_query_engine.py
    │                       # Read-only SQLite query tool
    ├── knowledge_search.py # Wikipedia search tool
    └── AgentSafeguardError.py
                            # Agent loop guardrail exception
```
## Extending the agent
To add a tool:
1. Create a Pydantic input model and tool function in `src/`.
2. Add the input model and function to `TOOL_SCHEMAS`, `TOOL_MAP`, and
   `INPUT_MODELS` in `src/agent_training.py`.
3. Document the tool's purpose and restrictions in `SYSTEM_PROMPT` or in the
   Pydantic field description.
4. Test both valid calls and rejected inputs.
## Configuration
The model and database paths are currently defined as constants in
`src/agent_training.py` and `src/sqlite_database.py`:
- `LANGUAGE_MODEL`: Groq model identifier
- `GROQ_API_KEY`: loaded from `.env`
- `DB_PATH`: `./mock_business.db`
