"""AI exports are lazy: provider/runtime/tool imports do not load Dash UI."""
from importlib import import_module

_EXPORTS = {'OllamaClient': ('ai_chat_ui', 'OllamaClient'),
 'ChatManager': ('ai_chat_ui', 'ChatManager'),
 'BatteryKnowledgeBase': ('ai_chat_ui', 'BatteryKnowledgeBase'),
 'MockOllamaClient': ('ai_chat_ui', 'MockOllamaClient'),
 'create_ollama_client': ('ai_chat_ui', 'create_ollama_client'),
 'create_chat_section': ('ai_chat_ui', 'create_chat_section'),
 'format_chat_message': ('ai_chat_ui', 'format_chat_message'),
 'format_streaming_message': ('ai_chat_ui', 'format_streaming_message'),
 'get_battery_expert_suggestions': ('ai_chat_ui', 'get_battery_expert_suggestions'),
 'TextSupervisor': ('text_supervisor', 'TextSupervisor')}
__all__ = list(_EXPORTS)

def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value
