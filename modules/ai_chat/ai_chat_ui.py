#!/usr/bin/env python3
"""
AI Chat module for OpenBSA App
Chat UI layout and API wrapper for Ollama streaming
"""

from modules.ui_icons import icon_title
import os
import json
import threading
import time
from typing import List, Dict, Any, Optional
import requests

from dash import html, dcc
import dash_bootstrap_components as dbc

from config import get_config, get_ollama_url, get_buffer_file_path, get_flag_file_path
from .settings_ui import create_ai_settings


def create_chat_section():
    """Create the main chat section with proper layout"""
    return html.Div([
        # Chat header - Sticky at top
        html.Div([
            html.Div([
                html.H5(icon_title("expert", "AI Battery Expert"), style={
                    "marginTop": "0px",
                    "marginBottom": "0px",
                    "color": "#1a202c",
                    "fontWeight": "600",
                    "fontSize": "clamp(16px, 1.3vw, 20px)",  # Responsive AI title,
                    "flex": "1"
                }),
                html.Span("Local AI",id="ai_provider_badge",className="ai-model-badge"),
                html.Button("⚙",id="ai_settings_btn",title="AI provider, skills and tools",n_clicks=0,
                            className="btn btn-light btn-sm",**{"aria-label":"AI settings"}),
                dbc.DropdownMenu([
                    dbc.DropdownMenuItem([
                        html.Span("⏰", style={"fontSize": "clamp(8px, 0.8vw, 14px)", "marginRight": "clamp(3px, 0.3vw, 6px)"}),
                        html.Span("Clear Today", style={"fontSize": "clamp(8px, 0.72vw, 14.4px)"})
                    ], id="clear-today-btn", n_clicks=0, style={
                        "padding": "clamp(2px, 0.2vw, 4px) clamp(6px, 0.6vw, 12px)",
                        "lineHeight": "1.2",
                        "minHeight": "auto"
                    }),
                    dbc.DropdownMenuItem(divider=True, style={"margin": "clamp(2px, 0.2vw, 4px) 0"}),
                    dbc.DropdownMenuItem([
                        html.Span("🗓️", style={"fontSize": "clamp(8px, 0.8vw, 14px)", "marginRight": "clamp(3px, 0.3vw, 6px)"}),
                        html.Span("Clear All History", style={"fontSize": "clamp(8px, 0.72vw, 14.4px)"})
                    ], id="clear-all-btn", n_clicks=0, style={
                        "padding": "clamp(2px, 0.2vw, 4px) clamp(6px, 0.6vw, 12px)",
                        "lineHeight": "1.2",
                        "minHeight": "auto"
                    })
                ],
                    label=html.Span("Clear", style={"fontSize": "clamp(10px, 0.8vw, 14px)"}),
                    size="sm",
                    color="light",
                    style={
                        "fontSize": "clamp(9px, 0.8vw, 16px)",
                        "padding": "0",
                        "display": "flex",
                        "alignItems": "center",
                        "lineHeight": "1.2",
                        "border": "none"
                    },
                    toggle_style={
                        "backgroundColor": "transparent",
                        "border": "1px solid #dee2e6",
                        "color": "#495057",
                        "fontSize": "clamp(9px, 0.8vw, 16px)",
                        "padding": "clamp(2px, 0.2vw, 4px) clamp(6px, 0.6vw, 12px)",
                        "height": "clamp(32px, 3.2vh, 40px)",
                        "borderRadius": "0.375rem"
                    },
                    className="compact-dropdown"
                )
            ], className="ai-header-row",style={
                "display": "flex",
                "alignItems": "center",
                "justifyContent": "space-between",
                "marginBottom": "clamp(8px, 0.8vh, 16px)"
            }),
        ], style={
            "padding": "20px 10px 0 20px",  # Increased right padding to align with chat box border
            #"backgroundColor": "#ffffff",
            "position": "sticky",
            "top": 0,
            "zIndex": 10,
            #"borderBottom": "1px solid #e9ecef",
            #"borderLeft": "1px solid #dee2e6",
        }),

        # Chat messages - Scrollable middle section
        html.Div([
            html.Div(id="chat_history", style={
                "background": "linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%)",
                "border": "1px solid #dee2e6",
                "borderRadius": "8px",
                "minHeight": "200px",
                "padding": "16px",
                "fontSize": "14px",
                "boxShadow": "inset 0 2px 4px rgba(0,0,0,0.04)",
                #"borderBottom": "1px solid #e5e7eb",
            }),
        ], style={
            "padding": "0 20px",
            "flex": "1",
            "overflowY": "auto",
            "overflowX": "hidden",
            "minHeight": "0",
            #"borderLeft": "1px solid #dee2e6",
            "borderLeft": "0",
        }),

        # Input area - Sticky at bottom
        html.Div([
            html.Label("Message to AI Battery Expert",htmlFor="chat_input",className="visually-hidden"),
            dbc.InputGroup([
                dbc.Input(
                    id="chat_input",
                    placeholder="Ask about battery design, materials, performance...",
                    type="text",
                    style={
                        "borderRadius": "8px 0 0 8px",
                        "border": "1px solid #dee2e6",
                        "fontSize": "14px",
                        "padding": "12px 16px"
                    }
                ),
                dbc.Button(
                    "Send",
                    id="chat_send_btn",
                    color="primary",
                    n_clicks=0,
                    style={
                        "borderRadius": "0 8px 8px 0",
                        "fontWeight": "600",
                        "padding": "12px 20px",
                        "backgroundColor": "#0d6efd",
                       # "border": "1px solid #0d6efd"
                    }
                ),
            ], style={
                "boxShadow": "0 2px 4px rgba(0,0,0,0.06)",
            }),
        ], style={
            "padding": "16px 20px 20px 20px",
            #"backgroundColor": "#ffffff",
            #"borderTop": "1px solid #e9ecef",
            #"borderLeft": "1px solid #dee2e6",
            "position": "sticky",
            "bottom": 0,
            "zIndex": 10,
           # "boxShadow": "0 -2px 4px rgba(0,0,0,0.04)",
        }),

        # Provider dialog and action trace share the existing lower-right pane.
        create_ai_settings(),
        # Hidden components for chat functionality
        dcc.Interval(id="stream_interval", interval=500, n_intervals=0, disabled=True),
    ], style={
        "height": "100%",
        "display": "flex",
        "flexDirection": "column",
    })


class OllamaClient:
    """Client for communicating with Ollama API"""

    def __init__(self, config=None, session_id=None):
        from datetime import datetime

        self.config = config or get_config()
        self.base_url = get_ollama_url(self.config)

        # Generate session ID if not provided
        if session_id is None:
            timestamp = datetime.now().strftime("%Y%m%d")
            self.session_id = f"session_{timestamp}"
        else:
            self.session_id = session_id

        self.buffer_file = get_buffer_file_path(self.config, self.session_id)
        self.flag_file = get_flag_file_path(self.config, self.session_id)
        self.streaming_cancelled = False

    def stream_chat(self, messages: List[Dict[str, str]], model: str = None) -> None:
        """Stream chat completion from Ollama"""
        if model is None:
            model = self.config.OLLAMA_MODEL

        self.streaming_cancelled = False

        # Clear buffer and set flag
        self._clear_buffer()
        self._set_streaming_flag()

        print(f"Starting Ollama API request to {self.base_url}")

        def fetch_stream():
            try:
                with requests.post(
                    f"{self.base_url}/api/chat",
                    json={"model": model, "messages": messages, "stream": True},
                    timeout=self.config.OLLAMA_TIMEOUT,
                    stream=True
                ) as response:
                    print(f"API response status: {response.status_code}")
                    response.raise_for_status()

                    for line in response.iter_lines(decode_unicode=True):
                        if self.streaming_cancelled or not self.flag_file.exists():
                            print("Stream cancelled by user")
                            break

                        if line:
                            try:
                                obj = json.loads(line)
                                if obj.get("done"):
                                    print("Stream completed")
                                    break

                                if "message" in obj and "content" in obj["message"]:
                                    chunk = obj["message"]["content"]
                                    self._append_to_buffer(chunk)

                            except json.JSONDecodeError as e:
                                print(f"JSON decode error: {e}")
                                continue

            except Exception as e:
                print(f"API request error: {e}")
                self._append_to_buffer(f"\n\n⚠️ Error: Could not connect to AI service. Please check that Ollama is running.")
            finally:
                self._clear_streaming_flag()

        # Start streaming in background thread
        thread = threading.Thread(target=fetch_stream, daemon=True)
        thread.start()

    def cancel_stream(self):
        """Cancel the current streaming request"""
        self.streaming_cancelled = True
        self._clear_streaming_flag()
        print("Stream cancellation requested")

    def is_streaming(self) -> bool:
        """Check if currently streaming"""
        return os.path.exists(self.flag_file)

    def get_buffer_content(self) -> str:
        """Get current buffer content"""
        try:
            with open(self.buffer_file, "r") as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def _clear_buffer(self):
        """Clear the buffer file"""
        try:
            open(self.buffer_file, "w").close()
        except Exception as e:
            print(f"Error clearing buffer: {e}")

    def _append_to_buffer(self, content: str):
        """Append content to buffer file"""
        try:
            with open(self.buffer_file, "a") as f:
                f.write(content)
                f.flush()
        except Exception as e:
            print(f"Error writing to buffer: {e}")

    def _set_streaming_flag(self):
        """Set flag to indicate streaming is active"""
        try:
            open(self.flag_file, "w").close()
        except Exception as e:
            print(f"Error setting flag: {e}")

    def _clear_streaming_flag(self):
        """Clear streaming flag"""
        try:
            os.remove(self.flag_file)
        except Exception as e:
            print(f"Error removing flag: {e}")

    def test_connection(self) -> bool:
        """Test connection to Ollama server"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False

    def get_available_models(self) -> List[str]:
        """Get list of available models"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
        except Exception as e:
            print(f"Error getting models: {e}")
        return []


class ChatManager:
    """Manages chat state and conversation history"""

    def __init__(self, config=None, session_id=None):
        from datetime import datetime

        self.config = config or get_config()

        # Generate session ID if not provided
        if session_id is None:
            timestamp = datetime.now().strftime("%Y%m%d")
            self.session_id = f"session_{timestamp}"
        else:
            self.session_id = session_id

        self.ollama_client = OllamaClient(config, self.session_id)
        self.conversation_history: List[Dict[str, str]] = []
        self.system_prompt = self._create_system_prompt()

    def _create_system_prompt(self) -> str:
        """Create system prompt for battery expert"""
        return """You are a knowledgeable battery expert specializing in lithium-ion battery design,
        electrochemistry, and PyBaMM (Python Battery Mathematical Modeling) simulations.

        Your expertise includes:
        - Battery cell design and optimization
        - Electrochemical modeling (DFN, SPMe, SPM models)
        - Material selection (anodes, cathodes, electrolytes, separators)
        - Battery testing protocols (CCCV, pulse, GITT)
        - Degradation mechanisms (SEI growth, lithium plating, active material loss, particle cracking)
        - Thermal management and safety
        - Pack design and configuration
        - PyBaMM software and simulation best practices

        Guidelines:
        - Provide accurate, technical information
        - Use appropriate scientific terminology
        - Give practical recommendations when possible
        - Explain complex concepts clearly
        - Reference relevant equations or principles when helpful
        - Keep responses focused and concise
        - If uncertain, acknowledge limitations and suggest resources

        The user is working with a PyBaMM Dash application for battery design and simulation.
        Help them understand parameters, interpret results, and optimize their battery designs."""

    def add_user_message(self, message: str):
        """Add user message to conversation history"""
        self.conversation_history.append({"role": "user", "content": message})

    def add_assistant_message(self, message: str):
        """Add assistant message to conversation history"""
        self.conversation_history.append({"role": "assistant", "content": message})

    def start_streaming_response(self, user_message: str):
        """Start streaming response from AI"""
        self.add_user_message(user_message)

        # Prepare messages for API (include system prompt)
        messages = [
            {"role": "system", "content": self.system_prompt}
        ] + self.conversation_history

        # Start streaming
        from .runtime import start
        start(self.session_id,self.conversation_history,self.system_prompt,
              getattr(self,"configuration_context",None),getattr(self,"result_context",None))

    def get_streaming_content(self) -> str:
        """Get current streaming content"""
        from .runtime import state
        return state(self.session_id)["text"]

    def is_streaming(self) -> bool:
        """Check if currently streaming"""
        from .runtime import state
        return state(self.session_id)["running"]

    def cancel_streaming(self):
        """Cancel current streaming"""
        from .runtime import stop
        stop(self.session_id)

    def finalize_streaming_response(self) -> str:
        """Finalize streaming response and add to history"""
        content = self.get_streaming_content()
        cleaned_content = self._clean_response(content)

        if cleaned_content.strip():
            self.add_assistant_message(cleaned_content)

        return cleaned_content

    def _clean_response(self, text: str) -> str:
        """Clean AI response text"""
        import re
        # Remove think tags and extra whitespace
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        return cleaned.strip()

    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get conversation history"""
        return self.conversation_history.copy()

    def clear_conversation(self):
        """Clear conversation history"""
        self.conversation_history.clear()
        from .runtime import clear
        clear(self.session_id)

    def export_conversation(self) -> str:
        """Export conversation as JSON string"""
        return json.dumps(self.conversation_history, indent=2)

    def import_conversation(self, json_str: str):
        """Import conversation from JSON string"""
        try:
            self.conversation_history = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid conversation format: {e}")


class BatteryKnowledgeBase:
    """Knowledge base for battery-related information"""

    @staticmethod
    def get_material_info(material: str) -> Dict[str, Any]:
        """Get information about a battery material"""
        from constants import MATERIAL_PROPERTIES

        material_info = {
            "Graphite": {
                "description": "Most common anode material for Li-ion batteries",
                "pros": ["Low cost", "Good cycle life", "Well understood"],
                "cons": ["Limited capacity", "Poor low-temperature performance"],
                "applications": ["Consumer electronics", "Electric vehicles"]
            },
            "LFP": {
                "description": "Lithium iron phosphate cathode material",
                "pros": ["Very safe", "Long cycle life", "Thermal stability"],
                "cons": ["Lower energy density", "Poor conductivity"],
                "applications": ["Energy storage", "Electric buses", "Power tools"]
            },
            "NMC": {
                "description": "Nickel manganese cobalt oxide cathode",
                "pros": ["High energy density", "Good power capability"],
                "cons": ["Safety concerns at high voltage", "Cobalt cost"],
                "applications": ["Electric vehicles", "Grid storage"]
            },
            # Add more materials as needed
        }

        info = material_info.get(material, {})
        if material in MATERIAL_PROPERTIES:
            info.update(MATERIAL_PROPERTIES[material])

        return info

    @staticmethod
    def get_model_comparison() -> Dict[str, Dict[str, Any]]:
        """Get comparison of different battery models"""
        return {
            "SPM": {
                "complexity": "Low",
                "accuracy": "Moderate",
                "speed": "Very Fast",
                "use_cases": ["Parameter studies", "Real-time control", "Education"],
                "limitations": ["No spatial gradients", "Single particle approximation"]
            },
            "SPMe": {
                "complexity": "Medium",
                "accuracy": "Good",
                "speed": "Fast",
                "use_cases": ["Design optimization", "Performance analysis"],
                "limitations": ["Single particle per electrode", "Simplified kinetics"]
            },
            "DFN": {
                "complexity": "High",
                "accuracy": "Excellent",
                "speed": "Slow",
                "use_cases": ["Detailed analysis", "Research", "Validation"],
                "limitations": ["Computationally expensive", "Many parameters"]
            },
            "ECM": {
                "complexity": "Very Low",
                "accuracy": "Low",
                "speed": "Very Fast",
                "use_cases": ["BMS Development", "SOC/SOH Estimation"],
                "limitations": ["Circuit-based representation", "Specialized applications"]
            }
        }

    @staticmethod
    def get_protocol_guidance(protocol_type: str) -> Dict[str, Any]:
        """Get guidance for different test protocols"""
        protocols = {
            "cccv": {
                "description": "Constant Current Constant Voltage charging/discharging",
                "when_to_use": "Standard performance testing, capacity measurement",
                "key_parameters": ["Current rate (C-rate)", "Voltage limits", "CV termination current"],
                "tips": [
                    "Use C/10 or C/20 for accurate capacity measurement",
                    "CV phase important for full charge",
                    "Monitor temperature during high-rate testing"
                ]
            },
            "pulse": {
                "description": "Intermittent current pulses with rest periods",
                "when_to_use": "Power capability testing, impedance analysis",
                "key_parameters": ["Pulse amplitude", "Pulse duration", "Rest time"],
                "tips": [
                    "Use 10-30 second pulses for power testing",
                    "Allow sufficient rest between pulses",
                    "Vary SOC for complete characterization"
                ]
            },
            "gitt": {
                "description": "Galvanostatic Intermittent Titration Technique",
                "when_to_use": "Measuring diffusion coefficients, OCV curves",
                "key_parameters": ["Step current", "Step time", "Relaxation time"],
                "tips": [
                    "Use low currents (C/20 or lower)",
                    "Ensure full relaxation between steps",
                    "Good for thermodynamic analysis"
                ]
            }
        }

        return protocols.get(protocol_type, {})

    @staticmethod
    def get_degradation_info(mode: str) -> Dict[str, Any]:
        """Get information about degradation mechanisms"""
        degradation_info = {
            "sei": {
                "name": "Solid Electrolyte Interphase Growth",
                "description": "Formation and growth of SEI layer on anode",
                "causes": ["Electrolyte decomposition", "High temperature", "Deep cycling"],
                "effects": ["Capacity loss", "Increased resistance", "Lithium inventory loss"],
                "mitigation": ["Optimize electrolyte", "Control temperature", "Limit voltage range"]
            },
            "plating": {
                "name": "Lithium Plating",
                "description": "Metallic lithium deposition on anode surface",
                "causes": ["High charging rates", "Low temperature", "Overcharge"],
                "effects": ["Capacity loss", "Safety hazard", "Dendrite formation"],
                "mitigation": ["Reduce charging rate", "Warm battery", "Improve anode design"]
            },
            "lam": {
                "name": "Loss of Active Material",
                "description": "Physical loss of active material from electrodes",
                "causes": ["Mechanical stress", "Binder degradation", "Particle cracking"],
                "effects": ["Capacity fade", "Power fade", "Increased resistance"],
                "mitigation": ["Better binders", "Particle engineering", "Stress management"]
            }
        }

        return degradation_info.get(mode, {})


# Utility functions for chat interface
def format_chat_message(role: str, content: str, timestamp: Optional[str] = None) -> html.Div:
    """Format a chat message for display"""

    if role == "user":
        return html.Div([
            html.Div(f"🤔 {content}", style={
                "textAlign": "right",
                "margin": "8px 0",
                "padding": "8px 12px",
                "backgroundColor": "#e3f2fd",
                "borderRadius": "12px 12px 4px 12px",
                "maxWidth": "80%",
                "marginLeft": "auto",
                "fontSize": "14px",
                "whiteSpace": "pre-line",
            })
        ])
    else:  # assistant
        return html.Div([
            dcc.Markdown(
                f"👩 {content}",
                mathjax=True,
                style={
                    "textAlign": "left",
                    "margin": "8px 0",
                    "padding": "8px 12px",
                    "backgroundColor": "#f5f5f5",
                    "borderRadius": "12px 12px 12px 4px",
                    "maxWidth": "80%",
                    "marginRight": "auto",
                    "fontSize": "14px",
                    "whiteSpace": "pre-line",
                },
                dangerously_allow_html=False,
                className="dash-markdown"
            )
        ])


def format_streaming_message(content: str) -> html.Div:
    """Format streaming message with typing indicator"""
    return html.Div([
        dcc.Markdown(
            f"🦇 {content}▌",
            mathjax=True,
            style={
                "textAlign": "left",
                "margin": "8px 0",
                "padding": "8px 12px",
                "backgroundColor": "#f0f8ff",
                "borderRadius": "12px 12px 12px 4px",
                "maxWidth": "80%",
                "marginRight": "auto",
                "fontSize": "14px",
                "opacity": "0.9",
                "whiteSpace": "pre-line",
                "border": "1px dashed #ccc"
            },
            dangerously_allow_html=False,
            className="dash-markdown"
        )
    ])


def get_battery_expert_suggestions() -> List[str]:
    """Get suggested questions for the battery expert"""
    return [
        "What's the difference between DFN and SPMe models?",
        "How do I choose between LFP and NMC cathodes?",
        "What causes SEI growth and how can I model it?",
        "What C-rate should I use for capacity testing?",
        "How does temperature affect battery performance?",
        "What are the key parameters for anode design?",
        "How do I interpret simulation results?",
        "What's the best protocol for cycle life testing?",
        "How do I optimize my battery pack configuration?",
        "What causes lithium plating and how to prevent it?"
    ]


# Mock Ollama client for testing when Ollama is not available
class MockOllamaClient(OllamaClient):
    """Mock client for testing without Ollama"""

    def __init__(self, config=None, session_id=None):
        super().__init__(config, session_id)
        self.mock_responses = [
            "Hello! I'm your battery expert assistant. I can help you with battery design, electrochemical modeling, and PyBaMM simulations.",
            "That's a great question about battery materials. Let me explain the key differences and help you make the best choice for your application.",
            "Based on your simulation parameters, I can see a few areas for optimization. Here are my recommendations...",
            "The DFN model is the most comprehensive but also the most computationally expensive. For your use case, I'd recommend...",
        ]
        self.response_index = 0

    def stream_chat(self, messages: List[Dict[str, str]], model: str = None):
        """Mock streaming chat"""
        self._clear_buffer()
        self._set_streaming_flag()

        def mock_stream():
            try:
                # Get mock response
                response = self.mock_responses[self.response_index % len(self.mock_responses)]
                self.response_index += 1

                # Simulate streaming by writing chunks
                words = response.split()
                for i, word in enumerate(words):
                    if self.streaming_cancelled:
                        break

                    self._append_to_buffer(word + " ")
                    time.sleep(0.1)  # Simulate typing delay

            except Exception as e:
                print(f"Mock stream error: {e}")
            finally:
                self._clear_streaming_flag()

        thread = threading.Thread(target=mock_stream, daemon=True)
        thread.start()

    def test_connection(self) -> bool:
        """Mock connection test"""
        return True

    def get_available_models(self) -> List[str]:
        """Mock available models"""
        return ["mock-battery-expert", "mock-general"]


# Factory function to create appropriate client
def create_ollama_client(config=None, session_id=None) -> OllamaClient:
    """Create Ollama client, falling back to mock if service unavailable"""
    config = config or get_config()

    if config.OLLAMA_HOST == "mock":
        return MockOllamaClient(config, session_id)

    client = OllamaClient(config, session_id)
    if client.test_connection():
        return client
    else:
        print("Warning: Ollama service not available, using mock client")
        return MockOllamaClient(config, session_id)
