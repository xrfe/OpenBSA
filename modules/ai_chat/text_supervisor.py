#!/usr/bin/env python3
"""

AI Chat Input/Output filtering for OpenBSA App

"""

import re

class TextSupervisor:
    def __init__(self,
                 allowed_topics=None,
                 blocked_keywords=None,
                 enforce_domain=True):
        """
        Text Supervisor for both input and output filtering.
        Ensures prompts and responses stay within the scientific domain
        (battery, electrochemistry, physics, chemistry).
        """

        # Domain keywords
        self.allowed_topics = allowed_topics or [
            # Core battery topics
            "battery", "batteries", "cell", "cells", "electrochemical", "electrode", "electrolyte",
            "anode", "cathode", "lithium", "li-ion", "lithium-ion", "energy storage",
            "power", "voltage", "current", "capacity", "energy density", "power density",

            # Battery materials
            "graphite", "silicon", "lto", "lfp", "nmc", "nca", "lco", "lmo", "lnmo",
            "separator", "binder", "active material", "conductive additive",

            # Simulation and modeling
            "simulation", "modeling", "pybamm", "dfn", "spm", "spme", "ecm",
            "doyle-fuller-newman", "single particle", "equivalent circuit",

            # Battery processes and phenomena
            "charging", "discharging", "cycling", "degradation", "aging", "sei", "plating",
            "diffusion", "kinetics", "transport", "thermal", "temperature", "heat",

            # Technical and scientific
            "parameter", "parameters", "validation", "optimization", "analysis", "data",
            "results", "performance", "efficiency", "chemistry", "physics", "engineering",
            "material science", "electrochemistry",

            # Application domains (battery-related)
            "electric vehicle", "ev", "grid storage", "renewable energy", "solar", "wind",
            "portable electronics", "smartphone", "laptop", "tablet"
            
            # Results and analysis
            "result", "results", "plot", "plots", "plotting", "figure", "figures", "fig", 
            "graph", "visualization", "curve", "curves", "simulation results", "data", 
            "experiments", "output", "analysis", "diagnostics", "comparison", "comparisons",
            
            # Scientific context
            "chemistry", "physics", "material science", "electrochemistry", "engineering"
        ]

        # Content we never want in prompts/responses
        self.blocked_keywords = blocked_keywords or [
            "politics", "political", "government", "election", "vote", "president",
            "military", "weapon", "gun", "war", "bomb", "explosive", "terrorism",
            "violence", "porn", "adult", "sex", "illegal", "gambling", "celebrity",
            "fashion", "movie", "entertainment", "stock market", "cryptocurrency",
            "cooking", "recipe", "sports", "real estate", "property", "investment"
        ]

        self.enforce_domain = enforce_domain

    # -------------------------------
    # 🔹 Input Filtering
    # -------------------------------
    def check_topic_relevance(self, user_msg):
        """
        Check if user input is allowed and relevant.
        Returns (is_relevant: bool, message: str).
        """

        user_msg_lower = user_msg.lower().strip()

        # 1. Prohibited topics
        for prohibited in self.blocked_keywords:
            if prohibited in user_msg_lower:
                return False, (
                    f"I'm focused on battery simulation and electrochemical modeling. "
                    f"I can't discuss topics related to {prohibited.title()}. "
                    f"Please ask me about battery design, simulation parameters, electrochemical processes, or technical issues instead!"
                )

        # 2. Allowed domain relevance
        is_relevant = any(allowed in user_msg_lower for allowed in self.allowed_topics)

        # 3. Greetings / general chit-chat → allowed
        greetings_and_general = [
            "hello", "hi", "hey", "thanks", "thank you", "please", "can you", "could you",
            "help", "assist", "question", "ask", "tell me", "explain", "what is", "how do",
            "good morning", "good afternoon", "good evening", "goodbye", "bye",
        ]
        is_greeting = any(g in user_msg_lower for g in greetings_and_general)

        if not is_relevant and not is_greeting and len(user_msg.strip()) > 10:
            return False, (
                "I'm **Battie**, your battery simulation assistant! 🔋\n\n"
                "I can help with:\n"
                "• **Battery modeling** (DFN, SPMe, SPM, ECM)\n"
                "• **Material selection** (anodes, cathodes, electrolytes)\n"
                "• **Simulation parameters** and optimization\n"
                "• **Results analysis** and interpretation\n"
                "• **Degradation mechanisms** and mitigation\n"
                "• **Protocol design** (CCCV, Pulse, GITT)\n\n"
                "Please ask me something about battery simulation, electrochemical modeling, or your current project!"
            )

        return True, user_msg

    # -------------------------------
    # 🔹 Output Filtering
    # -------------------------------
    def is_on_topic(self, text):
        """Check if the response contains allowed scientific topics."""
        return any(topic.lower() in text.lower() for topic in self.allowed_topics)

    def contains_blocked(self, text):
        """Check if response contains blocked terms."""
        return any(bad.lower() in text.lower() for bad in self.blocked_keywords)

    def supervise_output(self, raw_response,
                         fallback="⚠️ This response is outside the allowed domain. Please ask me about batteries, electrochemistry, physics, or chemistry."):
        """
        Post-process AI response:
        - Block unsafe content
        - Enforce domain relevance
        - Clean formatting
        """
        if not raw_response or not raw_response.strip():
            return ""

        # 1. Block unsafe
        if self.contains_blocked(raw_response):
            return "⚠️ Response blocked due to restricted content."

        # 2. Enforce domain
        if self.enforce_domain and not self.is_on_topic(raw_response):
            return fallback

        # 3. Clean formatting
        supervised = re.sub(r'\s+', ' ', raw_response).strip()

        return supervised
 
