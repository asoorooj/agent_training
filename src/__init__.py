from agent_training import run_agent

user_input = ""

try:

    result = run_agent(user_input)

    print("\nFinal Answer:", result)

except AgentSafeguardError as e:

    print("\nAgent Terminated:", str(e))

    print("\nLatest Agent Reasoning:")
    print(e.latest_response)

except Exception as e:

    print("\nAgent Error:", str(e))