from dj_library.domain.exceptions import AdapterNotFoundError


class AdapterRegistry:
    def __init__(self, adapters, key_attribute: str):
        self._adapters = {getattr(adapter, key_attribute): adapter for adapter in adapters}

    def get(self, key):
        try:
            return self._adapters[key]
        except KeyError as exc:
            available = ", ".join(str(value) for value in self.available())
            raise AdapterNotFoundError(f"Unknown adapter '{key}'. Available: {available}") from exc

    def available(self) -> list[str]:
        return sorted(str(key) for key in self._adapters)
