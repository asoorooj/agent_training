import hashlib
import json
import re
from groq import Groq
import os
from dotenv import load_dotenv

from safe_calculator import CalculatorInput, safe_calculator
from sqlite_query_engine import SQLiteQueryInput, sqlite_query_engine
from knowledge_search import WikipediaSearchInput, knowledge_search

load_dotenv()

DB_PATH = "./mock_business.db"
GROQ_API_TOKEN = os.environ.get("GROQ_API_KEY")
LANGUAGE_MODEL = "qwen/qwen3.8-27b"

# 2 Schema Serialization & Prompt Injector
TOOL_SCHEMAS = {
    "safe_calculator": CalculatorInput.model_json_schema(),
    "sqlite_query_engine": SQLiteQueryInput.model_json_schema(),
    "knowledge_search": WikipediaSearchInput.model_json_schema()
}

SYSTEM_PROMPT = f"""
You are an AI agent with access to the following tools.

Available Tool Schemas:
{json.dumps(TOOL_SCHEMAS, indent=2)}

You MUST follow this exact output format:

Thought: <brief reasoning plan>
Action: {{"tool": "<tool name>", "parameters": {{<kwargs>}}}}

If no tool is required, respond:

Thought: <brief reasoning plan>
Final Answer: <response>

Only use defined tools and provide arguments matching
their respective JSON schemas.
"""

# 3 Deterministic Action Dispatcher
TOOL_MAP = {
    "safe_calculator": safe_calculator,
    "sqlite_query_engine": sqlite_query_engine,
    "knowledge_search": knowledge_search
}

INPUT_MODELS = {
    "safe_calculator": CalculatorInput,
    "sqlite_query_engine": SQLiteQueryInput,
    "knowledge_search": WikipediaSearchInput
}


def execute_action(response: str):
    # 1. Extract the Action section
    match = re.search(
        r"Action:\s*(.*)",
        response,
        re.DOTALL
    )

    if not match:
        raise ValueError("No Action found in model response.")

    action_text = match.group(1).strip()

    # 2. Remove Markdown code formatting
    action_text = re.sub(r"^```(?:json)?\s*", "", action_text)
    action_text = re.sub(r"\s*```$", "", action_text)

    # 3. Extract the raw JSON object
    start = action_text.find("{")
    end = action_text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("No valid JSON object found.")

    action_json = action_text[start:end + 1]

    # 4. Parse JSON
    try:
        action = json.loads(action_json)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")

    # 5. Identify the requested tool
    tool_name = action.get("tool")
    parameters = action.get("parameters")

    if tool_name not in TOOL_MAP:
        raise ValueError(f"Unknown tool: {tool_name}")

    if not isinstance(parameters, dict):
        raise ValueError("Tool parameters must be a JSON object.")

    # 6. Validate parameters using the Pydantic schema
    validated_input = INPUT_MODELS[tool_name](**parameters)

    # 7. Execute the registered tool
    return TOOL_MAP[tool_name](**validated_input.model_dump())

client = Groq(
    api_key=GROQ_API_TOKEN,
)


def run_agent(user_input: str):

    count = 0
    maxAttempts = 8

    repetitiveActionCache = []

    def get_dict_hash(d: dict) -> str:
        canonical_str = json.dumps(
            d, sort_keys=True, separators=(",", ":")
        )
        return hashlib.sha256(
            canonical_str.encode("utf-8")
        ).hexdigest()

    # Context Compression
    def compress_observation(observation, max_chars=1500):

        observation = json.dumps(
            observation, default=str, indent=2
        )

        if len(observation) <= max_chars:
            return observation

        marker = "\n...[OBSERVATION TRUNCATED]...\n"
        available_chars = max_chars - len(marker)
        half = available_chars // 2

        return (
                observation[:half]
                + marker
                + observation[-(available_chars - half):]
        )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input}
    ]

    while True:

        # 1. Ask Groq to process the request
        response = client.chat.completions.create(
            model=LANGUAGE_MODEL,
            messages=messages,
            temperature=0
        )

        assistant_response = response.choices[0].message.content

        print("\nAgent:", assistant_response)

        # 2. Check if the model requested a tool
        if "Action:" in assistant_response:

            action_dict = json.loads(
                assistant_response.split("Action:", 1)[1].strip()
            )

            action_hash = get_dict_hash(action_dict)

            cache_size = len(repetitiveActionCache)

            # 3. Loop Safeguards & Anomaly Detectors

            # Step Budget Ceiling
            if count >= maxAttempts:
                raise AgentSafeguardError(
                    f"Step budget exceeded: maximum of "
                    f"{maxAttempts} tool executions reached.",
                    latest_response=assistant_response
                )

            # Repetitive Action Detector: Cyclical actions
            if (
                    cache_size >= 2
                    and repetitiveActionCache[cache_size - 2] == action_hash
            ):
                raise AgentSafeguardError(
                    "Cyclical action detected: action repeated "
                    "after two steps.",
                    latest_response=assistant_response
                )

            # Repetitive Action Detector: Consecutive actions
            if (
                    cache_size >= 1
                    and repetitiveActionCache[cache_size - 1] == action_hash
            ):
                raise AgentSafeguardError(
                    "Repetitive action detected: consecutive "
                    "action repeated.",
                    latest_response=assistant_response
                )

            repetitiveActionCache.append(action_hash)

            messages.append({
                "role": "assistant",
                "content": assistant_response
            })

            # 4. Execute the requested tool
            result = execute_action(assistant_response)

            print("\nTool Result:", result)

            # 5. Compress tool observation
            compressed_result = compress_observation(
                result, max_chars=1500
            )

            # 6. Send tool result back to Groq
            messages.append({
                "role": "user",
                "content": f"""
                Tool execution result:
                {compressed_result}

                Use this result to answer the original question.
                If another tool is needed, request it.
                Otherwise, provide your Final Answer.
                """
            })

            count += 1

        # 7. Return the final answer
        elif "Final Answer:" in assistant_response:

            return assistant_response.split(
                "Final Answer:", 1
            )[1].strip()

        else:
            raise RuntimeError(
                "Agent returned an invalid response format. "
                f"Latest response: {assistant_response}"
            )