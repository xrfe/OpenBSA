"""Built-in availability, exact model IDs and secret-free discovery callbacks."""
import pytest
from modules.ai_chat.skills import BUILTIN_SKILLS,list_skills,read_skill,save_skill
from modules.ai_chat.model_names import badge_text,display_model_name
from modules.ai_chat.settings import defaults,save_settings
from tests.test_ai_providers import callback


def test_builtin_skills_available_without_import_and_custom_edits_are_isolated(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert set(BUILTIN_SKILLS).issubset(list_skills("new-session"))
    original = read_skill("other","numerical_verification.md")
    save_skill("new-session","numerical_verification.md","# My custom verification")
    assert read_skill("new-session","numerical_verification.md") == "# My custom verification"
    assert read_skill("other","numerical_verification.md") == original
    assert "My custom" in read_skill("new-session","numerical_verification.md")


def test_short_model_labels_do_not_change_provider_identifier():
    model = r"E:\LLM\LFM\LFM2.5-8B-A1B-UD-Q4_K_M.gguf"
    assert badge_text("llama_cpp",model) == "Local AI · LFM2.5-8B"
    assert display_model_name("gemma3:latest") == "gemma3"
    assert badge_text("openai","gpt-4.1") == "OpenAI · gpt-4.1"


@pytest.mark.parametrize("provider",["llama_cpp","openai","claude","gemini"])
def test_model_discovery_produces_selectable_exact_ids_and_no_secrets(tmp_path,monkeypatch,provider):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    from modules.ai_chat import providers
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    with client.session_transaction() as session:
        owner = session["openbsa_session"]
    model = r"E:\LLM\LFM\LFM2.5-8B-A1B-UD-Q4_K_M.gguf" if provider=="llama_cpp" else "provider/model-id"
    settings = defaults(provider)
    settings.update(model=model,cloud_consent=True)
    save_settings(owner,settings,api_key="private-test-key")
    calls = []
    class Client:
        def __init__(self,settings,session):
            self.settings = settings
        def models(self):
            calls.append(True)
            return [model]
        def close(self):
            pass
    monkeypatch.setattr(providers,"ProviderClient",Client)
    response = callback(app,client,"test_connection",{"ai_settings_revision":1,
        "ai_provider":provider,"ai_settings_modal":True},"ai_settings_revision.data")
    assert response.status_code == 200
    assert "private-test-key" not in response.get_data(as_text=True)
    output = response.get_json()["response"]
    assert output["ai_available_models"]["options"][0]["value"] == model
    assert output["ai_available_models"]["value"] == model
    assert len(calls) == 1
    selected = callback(app,client,"select_model",{"ai_available_models":model},"ai_available_models.value")
    assert selected.get_json()["response"]["ai_model"]["value"] == model
    skills = callback(app,client,"skill_options",{"ai_settings_modal":True},"ai_settings_modal.is_open")
    assert set(BUILTIN_SKILLS).issubset({o["value"] for o in skills.get_json()["response"]["ai_enabled_skills"]["options"]})
