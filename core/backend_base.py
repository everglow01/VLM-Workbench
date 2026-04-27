class BaseVLMBackend:
    def analyze(self, image_b64: str, prompt: str) -> dict:
        raise NotImplementedError

    def is_available(self) -> bool:
        raise NotImplementedError
