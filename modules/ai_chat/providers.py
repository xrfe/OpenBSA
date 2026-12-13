"""Small HTTP adapters with native provider tool-call round trips.

The common conversation is converted at the transport boundary. Gemini's raw
model content is preserved so thought signatures survive a tool round trip.
"""
from dataclasses import dataclass, field
import json
import time
import uuid
from urllib.parse import quote
import requests
from .settings import CLOUD, get_key


class ProviderError(RuntimeError):
    pass


class ProviderContextLimit(ProviderError):
    """The server rejected a completion because its prompt exceeded context."""


def _llama_context_limit(data):
    error = data.get("error") if isinstance(data, dict) else None
    return isinstance(error, dict) and (
        error.get("type") == "exceed_context_size_error"
        or "exceeds the available context size" in str(error.get("message", "")).lower()
    )


@dataclass
class Reply:
    text: str = ""
    calls: list = field(default_factory=list)
    raw: dict = field(default_factory=dict)


def _arguments(value):
    if isinstance(value,str):
        try:
            value = json.loads(value)
        except (ValueError,TypeError):
            raise ProviderError("Provider returned malformed tool arguments") from None
    if not isinstance(value,dict):
        raise ProviderError("Provider returned non-object tool arguments")
    return value


def _openai_messages(messages):
    result = []
    for message in messages:
        item = {"role":message["role"],"content":message.get("content","")}
        if message.get("calls"):
            item["tool_calls"] = [{"id":c["id"],"type":"function","function":{
                "name":c["name"],"arguments":json.dumps(c["arguments"])}} for c in message["calls"]]
        if message["role"] == "tool":
            item["tool_call_id"] = message["call_id"]
        result.append(item)
    return result


def _claude_messages(messages):
    output = []
    system = "\n\n".join(m["content"] for m in messages if m["role"]=="system")
    for message in messages:
        if message["role"] == "system":
            continue
        role = "user" if message["role"] == "tool" else message["role"]
        if message["role"] == "tool":
            content = [{"type":"tool_result","tool_use_id":message["call_id"],"content":message["content"]}]
        elif message.get("raw",{}).get("claude_content"):
            content = message["raw"]["claude_content"]
        else:
            content = [{"type":"text","text":message.get("content","") or " "}]
        if output and output[-1]["role"]==role:
            output[-1]["content"].extend(content)
        else:
            output.append({"role":role,"content":content})
    return system,output


def _gemini_messages(messages):
    system = "\n\n".join(m["content"] for m in messages if m["role"]=="system")
    output = []
    for message in messages:
        if message["role"] == "system":
            continue
        if message.get("raw",{}).get("gemini_content"):
            output.append(message["raw"]["gemini_content"])
            continue
        role = "model" if message["role"]=="assistant" else "user"
        if message["role"] == "tool":
            parts = [{"functionResponse":{"name":message["name"],"response":json.loads(message["content"])}}]
            if message.get("provider_id"):
                parts[0]["functionResponse"]["id"] = message["provider_id"]
        else:
            parts = [{"text":message.get("content","") or " "}]
        if output and output[-1]["role"]==role:
            output[-1]["parts"].extend(parts)
        else:
            output.append({"role":role,"parts":parts})
    return system,output


class ProviderClient:
    def __init__(self,settings,session,http=None):
        self.settings = settings
        self.session = session
        self.http = http or requests.Session()
        self.http.trust_env = False  # Keys never flow through an implicit proxy.
        self.response = None

    def close(self):
        if self.response is not None:
            self.response.close()
        self.http.close()

    def _headers(self):
        provider = self.settings["provider"]
        key = get_key(self.session,provider)
        if provider in CLOUD and not key:
            raise ProviderError("No API key configured for this provider")
        if provider in CLOUD and not self.settings["cloud_consent"]:
            raise ProviderError("Enable data sharing for the selected cloud provider in AI settings")
        headers = {"Content-Type":"application/json"}
        if provider == "claude":
            headers.update({"x-api-key":key,"anthropic-version":"2023-06-01"})
        elif provider == "gemini":
            headers["x-goog-api-key"] = key
        elif key:
            headers["Authorization"] = "Bearer "+key
        return headers

    def _request(self,method,url,**kwargs):
        try:
            response = self.http.request(method,url,headers=self._headers(),
                timeout=(5,self.settings["timeout"]),allow_redirects=False,**kwargs)
            self.response = response
            if not 200<=response.status_code<300:
                code = response.status_code
                with response:
                    if (self.settings["provider"] == "llama_cpp" and method == "POST"
                            and code in (400, 413, 422)):
                        try:
                            context_limit = _llama_context_limit(response.json())
                        except ValueError:
                            context_limit = False
                        if context_limit:
                            raise ProviderContextLimit("The llama.cpp request exceeded the model context limit")
                raise ProviderError(f"AI provider HTTP {code}; check credentials, model access or server availability")
            return response
        except requests.Timeout:
            raise ProviderError("AI provider timed out") from None
        except requests.RequestException:
            raise ProviderError("Cannot reach the selected AI server") from None

    def models(self):
        provider = self.settings["provider"]
        path = "/api/tags" if provider=="ollama" else "/models"
        with self._request("GET",self.settings["base_url"]+path) as response:
            data = response.json()
        values = data.get("models",[]) if provider in ("gemini","ollama") else data.get("data",[])
        return [str(item.get("name") or item.get("id")) for item in values][:100]

    def complete(self,messages,tools,on_text=lambda text:None,cancel=None):
        settings = self.settings
        provider = settings["provider"]
        if not settings["model"]:
            raise ProviderError("Enter a model identifier in AI settings")
        common_tools = [{"type":"function","function":tool} for tool in tools]
        if provider in ("openai","llama_cpp"):
            payload = {"model":settings["model"],"messages":_openai_messages(messages),"stream":True}
            payload["max_completion_tokens" if provider=="openai" else "max_tokens"] = settings["max_tokens"]
            if tools:
                payload["tools"] = common_tools
            return self._openai_stream(payload,on_text,cancel)
        if provider == "claude":
            system,conversation = _claude_messages(messages)
            payload = {"model":settings["model"],"system":system,"messages":conversation,"max_tokens":settings["max_tokens"]}
            if tools:
                payload["tools"] = [{"name":t["name"],"description":t["description"],"input_schema":t["parameters"]} for t in tools]
            with self._request("POST",settings["base_url"]+"/messages",json=payload) as response:
                data = response.json()
            content = data.get("content",[])
            text = "".join(b.get("text","") for b in content if b.get("type")=="text")
            calls = [dict(id=b["id"],name=b["name"],arguments=_arguments(b["input"])) for b in content if b.get("type")=="tool_use"]
            on_text(text)
            return Reply(text,calls,{"claude_content":content})
        if provider == "gemini":
            system,contents = _gemini_messages(messages)
            payload = {"systemInstruction":{"parts":[{"text":system}]},"contents":contents,
                       "generationConfig":{"maxOutputTokens":settings["max_tokens"]}}
            if tools:
                payload["tools"] = [{"functionDeclarations":[{"name":t["name"],"description":t["description"],
                    "parametersJsonSchema":t["parameters"]} for t in tools]}]
            model = settings["model"].removeprefix("models/")
            with self._request("POST",settings["base_url"]+"/models/"+quote(model,safe="")+":generateContent",json=payload) as response:
                data = response.json()
            candidates = data.get("candidates",[])
            if not candidates:
                raise ProviderError("Gemini returned no candidate; check provider filtering and model settings")
            content = candidates[0].get("content",{})
            parts = content.get("parts",[])
            text = "".join(p.get("text","") for p in parts if not p.get("thought"))
            calls = []
            for part in parts:
                if "functionCall" in part:
                    call = part["functionCall"]
                    calls.append(dict(id=call.get("id") or uuid.uuid4().hex,name=call["name"],
                                      arguments=_arguments(call.get("args",{})),provider_id=call.get("id")))
            on_text(text)
            return Reply(text,calls,{"gemini_content":content})
        # Preserve the application's existing Ollama endpoint.
        ollama_messages = _openai_messages(messages)
        for item,source in zip(ollama_messages,messages):
            if item["role"]=="tool":
                item.pop("tool_call_id",None)
                item["tool_name"] = source["name"]
            for call in item.get("tool_calls",[]):
                call["function"]["arguments"] = json.loads(call["function"]["arguments"])
        payload = {"model":settings["model"],"messages":ollama_messages,"stream":False,
                   "options":{"num_predict":settings["max_tokens"]}}
        if tools:
            payload["tools"] = common_tools
        with self._request("POST",settings["base_url"]+"/api/chat",json=payload) as response:
            message = response.json().get("message",{})
        text = message.get("content","")
        calls = [dict(id=c.get("id") or uuid.uuid4().hex,name=c["function"]["name"],
                      arguments=_arguments(c["function"]["arguments"])) for c in message.get("tool_calls",[])]
        on_text(text)
        return Reply(text,calls)

    def _openai_stream(self,payload,on_text,cancel):
        chunks,calls = [],{}
        with self._request("POST",self.settings["base_url"]+"/chat/completions",json=payload,stream=True) as response:
            response.encoding = "utf-8"
            for line in response.iter_lines(decode_unicode=True,chunk_size=1):
                if cancel and cancel.is_set():
                    raise ProviderError("AI response stopped")
                if not line or not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if raw=="[DONE]":
                    break
                try:
                    data = json.loads(raw)
                except ValueError:
                    raise ProviderError("AI provider returned malformed streaming JSON") from None
                if data.get("error"):
                    if self.settings["provider"] == "llama_cpp" and _llama_context_limit(data):
                        raise ProviderContextLimit("The llama.cpp request exceeded the model context limit")
                    raise ProviderError("AI provider returned a streaming error")
                for choice in data.get("choices") or []:
                    delta = choice.get("delta") or {}
                    text = delta.get("content") or ""
                    if text:
                        chunks.append(text)
                        on_text(text)
                    for call in delta.get("tool_calls") or []:
                        current = calls.setdefault(call.get("index",0),{"id":"","name":"","arguments":""})
                        if call.get("id"):
                            current["id"] = call["id"]
                        function = call.get("function") or {}
                        name = function.get("name") or ""
                        arguments = function.get("arguments")
                        if not isinstance(name, str) or (arguments is not None and not isinstance(arguments, (str, dict))):
                            raise ProviderError("AI provider returned a malformed tool-call chunk")
                        current["name"] += name
                        current["arguments"] += json.dumps(arguments) if isinstance(arguments,dict) else arguments or ""
        for call in calls.values():
            call["id"] = call["id"] or uuid.uuid4().hex
            call["arguments"] = _arguments(call["arguments"] or "{}")
        return Reply("".join(chunks),list(calls.values()))
