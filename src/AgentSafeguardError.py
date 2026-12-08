class AgentSafeguardError(RuntimeError):

    def __init__(self, message, latest_response):
        super().__init__(message)
        self.latest_response = latest_response