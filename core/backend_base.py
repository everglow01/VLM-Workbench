class BaseVLMBackend:
    def analyze(self, image_b64: str, prompt: str) -> tuple[dict, dict | None]:
        """Returns (parsed_json, usage_dict_or_None).

        usage_dict shape: {prompt_tokens, completion_tokens, total_tokens}.
        """
        raise NotImplementedError

    def is_available(self) -> bool:
        raise NotImplementedError
