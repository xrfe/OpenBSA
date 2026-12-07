"""Provider settings and user Markdown workflows beside the existing chat header."""
from dash import html,dcc
import dash_bootstrap_components as dbc
from .settings import PROVIDERS
from .skills import EXAMPLE


def _number(label,identifier,value,low,high):
    return dbc.Col([dbc.Label(label,html_for=identifier),dbc.Input(id=identifier,type="number",value=value,min=low,max=high,step=1)],md=4)


def create_ai_settings():
    return html.Div([
        dcc.Store(id="ai_settings_revision",data=0),
        dcc.Store(id="ai_skill_revision",data=0),
        dcc.Download(id="ai_skill_download"),
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("AI Battery Expert settings")),
            dbc.ModalBody([
                dbc.Tabs([
                    dbc.Tab([
                        dbc.Label("Provider",html_for="ai_provider"),
                        dcc.Dropdown(id="ai_provider",options=[{"label":v["label"],"value":k} for k,v in PROVIDERS.items()],
                                     value="ollama",clearable=False),
                        html.Div(id="ai_provider_help",className="text-muted small my-2"),
                        dbc.Label("Model identifier",html_for="ai_model"),
                        dbc.Input(id="ai_model",type="text",placeholder="Exact model ID available to your server or account",maxLength=150),
                        dbc.Label("Available models",html_for="ai_available_models",className="mt-2"),
                        dcc.Dropdown(id="ai_available_models",options=[],value=None,
                                     placeholder="Apply connection settings to discover models",clearable=False),
                        html.Div([
                            dbc.Label("Local server base URL",html_for="ai_base_url",className="mt-2"),
                            dbc.Input(id="ai_base_url",type="url",value="http://127.0.0.1:8080/v1"),
                        ],id="ai_local_url_container"),
                        dbc.Label("API key (optional for a local server)",html_for="ai_api_key",className="mt-2"),
                        dbc.Input(id="ai_api_key",type="password",value="",placeholder="Enter a new key; blank keeps the existing key",autoComplete="off",persistence=False),
                        html.Small(id="ai_key_status",className="text-muted"),
                        dbc.Checklist(id="ai_clear_key",options=[{"label":"Forget the key held by this app (environment keys remain available)","value":"clear"}],value=[],className="my-2"),
                        html.Div(dbc.Checklist(id="ai_cloud_consent",options=[{"label":"Allow sending messages, enabled skills and shared app context to this cloud provider","value":"allow"}],value=[]),id="ai_cloud_consent_container"),
                        dbc.Checklist(id="ai_share_context",options=[{"label":"Share the current configuration and measured result summaries with this provider","value":"share"}],value=["share"],className="my-2"),
                        dbc.Row([_number("Request timeout [s]","ai_timeout",60,5,180),
                                 _number("Output token limit","ai_max_tokens",2048,128,8192)],className="g-2"),
                        html.P("Keys stay in server memory for this session or come from environment variables. They are not saved with simulations. A restart clears keys entered here.",className="text-muted small mt-3"),
                        html.P("Apply settings to discover available models automatically. Select a model, then Apply settings again. You can also enter an exact model ID above.",className="small text-muted mb-1"),
                        dbc.Button("Test connection / list models",id="ai_test_connection",color="secondary",outline=True,size="sm",className="mt-1"),
                        html.Div(id="ai_connection_status",role="status",className="small mt-2"),
                    ],label="Connection",tab_id="connection",className="pt-3"),
                    dbc.Tab([
                        dbc.Label("Tool permissions",html_for="ai_tool_mode"),
                        dcc.Dropdown(id="ai_tool_mode",options=[
                            {"label":"Chat only","value":"off"},
                            {"label":"Inspect and validate (no simulation runs)","value":"inspect"},
                            {"label":"Allow bounded simulation runs","value":"run"}],value="inspect",clearable=False),
                        html.P("Run tools create candidate jobs without changing your controls. Stop cancels this AI turn and its unfinished jobs. Skills cannot override permissions or limits.",className="small text-muted mt-2"),
                        html.P("Inspect mode supports result analysis but cannot start simulations. Select Allow bounded simulation runs and Apply settings to let AI run jobs. DFN is the P2D model.",className="small text-muted"),
                        dbc.Row([_number("Runs per message","ai_max_runs",1,1,5),_number("Provider rounds","ai_max_rounds",8,1,12),
                                 _number("Turn time limit [s]","ai_wall_seconds",180,15,600)],className="g-2"),
                        html.Hr(),
                        dbc.Label("Enabled skills for this provider",html_for="ai_enabled_skills"),
                        dcc.Dropdown(id="ai_enabled_skills",options=[],value=[],multi=True,placeholder="Choose built-in or saved .md workflows"),
                        dbc.Label("Open a built-in or saved skill",html_for="ai_skill_select",className="mt-3"),
                        dcc.Dropdown(id="ai_skill_select",options=[],value=None,placeholder="Select a file to edit"),
                        dbc.Label("Skill filename",html_for="ai_skill_name",className="mt-2"),
                        dbc.Input(id="ai_skill_name",value="compare-radii.md",maxLength=67),
                        dbc.Label("Markdown instructions",html_for="ai_skill_content",className="mt-2"),
                        dbc.Textarea(id="ai_skill_content",value=EXAMPLE,style={"minHeight":"200px","fontFamily":"monospace"}),
                        html.Div([
                            dbc.Button("Save skill",id="ai_save_skill",size="sm",color="secondary",className="me-2"),
                            dbc.Button("Download .md",id="ai_download_skill",size="sm",color="secondary",outline=True,className="me-2"),
                            dcc.Upload(id="ai_upload_skill",children=dbc.Button("Import .md",size="sm",color="secondary",outline=True),accept=".md,text/markdown,text/plain",multiple=False),
                        ],className="d-flex mt-2"),
                        html.Div(id="ai_skill_status",role="status",className="small mt-2"),
                        html.P("Three built-in workflows are available to every session. Saving edits creates your own session copy. Skills are plain Markdown instructions, not executable scripts; up to 32 KiB per file. Download your files for reuse or backup.",className="small text-muted mt-2"),
                    ],label="Skills & tools",tab_id="skills",className="pt-3"),
                ],active_tab="connection"),
                html.Div(id="ai_settings_status",role="status",className="mt-3"),
            ]),
            dbc.ModalFooter([
                dbc.Button("Close",id="ai_settings_close",color="secondary",outline=True),
                dbc.Button("Apply settings",id="ai_settings_apply",color="primary"),
            ]),
        ],id="ai_settings_modal",is_open=False,size="lg",scrollable=True,backdrop="static"),
        html.Details([html.Summary("AI actions and jobs",className="small text-muted"),
                      html.Pre(id="ai_action_trace",style={"whiteSpace":"pre-wrap","maxHeight":"150px","overflowY":"auto","fontSize":"11px"}),
                      dbc.Button("Load completed AI result",id="ai_load_result",size="sm",color="secondary",outline=True),
                      html.Span(id="ai_load_status",role="status",className="small ms-2")],
                     style={"padding":"0 20px","flexShrink":0}),
    ])
