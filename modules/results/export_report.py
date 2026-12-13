#!/usr/bin/env python3
"""
AI-Powered Export Report Generator for OpenBSA App
Comprehensive reporting template with AI analysis for simulation engineers and experimentalists
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
import requests

from config import get_ollama_url, get_config
from modules.ai_chat import create_ollama_client


@dataclass
class ReportSection:
    """Structure for report sections"""
    title: str
    content: str
    data: Optional[Dict[str, Any]] = None
    charts: Optional[List[str]] = None
    importance: str = "medium"  # low, medium, high, critical


@dataclass 
class ReportMetadata:
    """Metadata for the generated report"""
    generated_at: str
    simulation_id: str
    model_type: str
    protocol_type: str
    analyst_name: Optional[str] = None
    organization: Optional[str] = None


class AIReportGenerator:
    """AI-powered comprehensive report generator for battery simulations"""
    
    def __init__(self):
        """Initialize the report generator"""
        pass  # Configuration is handled by ai_chat module
        
        # Professional report template sections
        self.template_sections = [
            "executive_summary",
            "simulation_overview", 
            "key_findings",
            "performance_analysis",
            "thermal_analysis",
            "degradation_assessment",
            "efficiency_metrics",
            "safety_evaluation",
            "recommendations",
            "experimental_validation",
            "technical_appendix"
        ]
        
        # Industry-standard performance thresholds
        self.performance_thresholds = {
            "energy_density": {"excellent": 250, "good": 200, "acceptable": 150, "poor": 100},  # Wh/kg
            "power_density": {"excellent": 500, "good": 300, "acceptable": 200, "poor": 100},   # W/kg
            "round_trip_efficiency": {"excellent": 95, "good": 90, "acceptable": 85, "poor": 80},  # %
            "cycle_life": {"excellent": 3000, "good": 2000, "acceptable": 1000, "poor": 500},  # cycles
            "capacity_retention": {"excellent": 90, "good": 85, "acceptable": 80, "poor": 70},  # % after cycles
            "voltage_efficiency": {"excellent": 95, "good": 92, "acceptable": 88, "poor": 85}   # %
        }
    
    def generate_comprehensive_report(self, simulation_results, simulation_metadata):
        """Produce a reproducible numerical report without unrequested AI calls."""
        from dataclasses import asdict
        analysis = self._analyze_simulation_data(simulation_results)
        source = simulation_results.get("solutions", [simulation_results])[0]
        config = source.get("_config", {})
        metadata = asdict(ReportMetadata(
            generated_at=datetime.now().isoformat(),
            simulation_id=source.get("_job_id", source.get("_solution_id", simulation_metadata.get("simulation_id", "unspecified"))),
            model_type=config.get("model_type", simulation_metadata.get("model_type", "Unknown")),
            protocol_type=config.get("protocol_type", simulation_metadata.get("protocol_type", "Unknown")),
        ))
        sections = {}
        sections["configuration_and_provenance"] = asdict(ReportSection(
            title="Configuration and parameter provenance",
            content=json.dumps({"configuration": config, "provenance": source.get("_provenance", {})},
                               indent=2, ensure_ascii=False),
            data={"configuration": config, "provenance": source.get("_provenance", {})},
        ))
        if "_protocol_execution" in source or source.get("_warnings"):
            execution = {"termination": source.get("_termination"),
                         "steps": source.get("_protocol_execution", source.get("_pack_steps")),
                         "warnings": source.get("_warnings", [])}
            sections["protocol_execution"] = asdict(ReportSection(
                title="Protocol execution",
                content=json.dumps(execution, indent=2, ensure_ascii=False),
                data=execution,
            ))
        for name in ("performance_metrics", "thermal_metrics", "efficiency_metrics", "statistical_analysis", "quality_indicators"):
            sections[name] = asdict(ReportSection(
                title=name.replace("_", " ").title(),
                content=json.dumps(analysis[name], indent=2, ensure_ascii=False),
                data=analysis[name],
            ))
        sections["limitations"] = asdict(ReportSection(
            title="Validation and limitations",
            content="This report describes simulated values, not experimentally validated performance. "
                    "Safety, lifetime, industry ratings and round-trip efficiency are not established. "
                    "Missing SOC, mass and cycle inputs remain unavailable. No AI provider was contacted.",
        ))
        return {"metadata": metadata, "sections": sections, "raw_analysis": analysis,
                "performance_rating": {"overall_rating": "Not assessed", "overall_score": None},
                "export_formats": ["JSON", "HTML", "Markdown"], "charts_included": [],
                "_schema_version": 1}

    def _analyze_simulation_data(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze measured quantities using the shared units/sign convention."""
        from modules.result_contract import finalize_result, result_metrics
        from modules.simulations.profile_results import ADAPTIVE_REPORTING
        if results.get("solutions"):
            if len(results["solutions"]) != 1:
                raise ValueError("Select exactly one run for a report")
            results = results["solutions"][0]
        results = finalize_result(results)
        metrics = result_metrics(results)
        adaptive = results.get("_provenance", {}).get("cell_profile", {}).get("reporting") == ADAPTIVE_REPORTING
        time = results["time_seconds"]

        def average(values):
            if adaptive and values.shape[-1] == len(time):
                from modules.results.contract import time_mean
                return time_mean(values, time)
            return float(np.mean(values))

        voltage = np.asarray(results["voltage"])
        performance = {
            "energy_delivered": metrics["energy_delivered"],
            "capacity_delivered": metrics["capacity_utilized"],
            "charge_energy": metrics["charge_energy"],
            "charge_capacity": metrics["charge_capacity"],
            "average_voltage": average(voltage),
            "voltage_range": float(np.ptp(voltage)),
        }
        for key in ("final_soc", "capacity_utilization", "energy_density", "power_density"):
            if metrics.get(key) is not None:
                performance[key] = metrics[key]
        thermal = {}
        if results.get("temperature"):
            temperature = np.asarray(results["temperature"])
            average_temperature = average(temperature)
            thermal = {
                "max_temperature": float(np.max(temperature)),
                "min_temperature": float(np.min(temperature)),
                "temperature_rise": float(np.ptp(temperature)),
                "average_temperature": average_temperature,
                "temperature_stability": (float(np.sqrt(average((temperature - average_temperature) ** 2)))
                                          if adaptive else float(np.std(temperature))),
                "thermal_runaway_risk": "Not established by this simulation",
            }
        statistics = {}
        for name, values in results.items():
            if not name.startswith("_") and isinstance(values, (list, np.ndarray)) and len(values) > 1:
                values = np.asarray(values, dtype=float)
                mean = average(values)
                std = float(np.sqrt(average((values - mean) ** 2))) if adaptive else float(np.std(values))
                statistics[name] = {
                    "mean": mean, "std": std,
                    "min": float(np.min(values)), "max": float(np.max(values)),
                    "cv": std / abs(mean) * 100 if mean else None,
                }
        return {
            "performance_metrics": performance,
            "thermal_metrics": thermal,
            "efficiency_metrics": {"charge_energy": metrics["charge_energy"],
                                   "discharge_energy": metrics["energy_delivered"]},
            "safety_metrics": {"overall_safety_rating": "Not established"},
            "degradation_metrics": {}, "comparative_analysis": {},
            "statistical_analysis": statistics,
            "quality_indicators": {"simulation_convergence": "Completed",
                                   "physics_consistency": "Requires benchmark validation"},
            "units": results["_units"],
        }

    def _generate_section(self, section_name: str, analysis: Dict[str, Any], 
                         metadata: ReportMetadata) -> ReportSection:
        """Generate AI-powered report section"""
        
        # Create context for AI
        context = self._create_ai_context(section_name, analysis, metadata)
        
        # Get AI analysis
        ai_content = self._get_ai_analysis(context, section_name)
        
        # Create section with AI content
        section = ReportSection(
            title=self._get_section_title(section_name),
            content=ai_content,
            data=self._extract_section_data(section_name, analysis),
            importance=self._get_section_importance(section_name)
        )
        
        return section
    
    def _create_ai_context(self, section_name: str, analysis: Dict[str, Any], 
                          metadata: ReportMetadata) -> str:
        """Create context string for AI analysis"""
        
        context = f"""
        Battery Simulation Analysis Report - {section_name.replace('_', ' ').title()}
        
        Simulation Details:
        - Model Type: {metadata.model_type}
        - Protocol: {metadata.protocol_type}
        - Generated: {metadata.generated_at}
        
        Key Performance Data:
        """
        
        # Add relevant data based on section
        if section_name == "executive_summary":
            context += f"""
            - Energy Delivered: {analysis['performance_metrics'].get('energy_delivered', 'N/A'):.2f} Wh
            - Capacity Utilization: {analysis['performance_metrics'].get('capacity_utilization', 'N/A'):.1f}%
            - Round-trip Efficiency: {analysis['efficiency_metrics'].get('round_trip_efficiency', 'N/A'):.1f}%
            - Max Temperature: {analysis['thermal_metrics'].get('max_temperature', 'N/A'):.1f}°C
            - Safety Rating: {analysis['safety_metrics'].get('overall_safety_rating', 'N/A')}
            """
        
        elif section_name == "performance_analysis":
            perf = analysis.get('performance_metrics', {})
            context += f"""
            - Energy Density: {perf.get('energy_density', 'N/A'):.1f} Wh/kg
            - Power Density: {perf.get('power_density', 'N/A'):.1f} W/kg
            - Voltage Range: {perf.get('voltage_range', 'N/A'):.3f} V
            - Capacity Delivered: {perf.get('capacity_delivered', 'N/A'):.2f} Ah
            """
        
        elif section_name == "thermal_analysis":
            thermal = analysis.get('thermal_metrics', {})
            context += f"""
            - Temperature Rise: {thermal.get('temperature_rise', 'N/A'):.1f}°C
            - Thermal Stability: {thermal.get('temperature_stability', 'N/A'):.2f}°C std
            - Thermal Runaway Risk: {thermal.get('thermal_runaway_risk', 'N/A')}
            """
        
        return context
    
    def _get_ai_analysis(self, context: str, section_name: str) -> str:
        """Get AI-powered analysis using Ollama through ai_chat module"""
        
        prompt = f"""
        As a senior battery engineer, analyze the following simulation data and provide a comprehensive {section_name.replace('_', ' ')} section for a technical report.
        
        {context}
        
        Provide:
        1. Technical analysis with specific insights
        2. Engineering implications
        3. Industry comparisons where relevant
        4. Actionable recommendations
        5. Risk assessments if applicable
        
        Write in professional technical language suitable for both simulation engineers and experimentalists.
        Focus on practical insights that drive design decisions.
        """
        
        try:
            # Use the ai_chat module for proper Ollama integration
            print(f"DEBUG: Attempting AI analysis using ai_chat module")
            
            # Create Ollama client using the proper module
            ollama_client = create_ollama_client()
            
            # Use the same API endpoint and format as ai_chat module
            messages = [
                {"role": "user", "content": prompt}
            ]
            
            response = requests.post(
                f"{ollama_client.base_url}/api/chat",
                json={
                    "model": ollama_client.config.OLLAMA_MODEL,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,  # Lower temperature for technical accuracy
                        "top_p": 0.9,
                        "num_predict": 1000  # Use num_predict instead of max_tokens for Ollama
                    }
                },
                timeout=ollama_client.config.OLLAMA_TIMEOUT
            )
            
            print(f"DEBUG: Ollama response status: {response.status_code}")
            
            if response.status_code == 200:
                response_data = response.json()
                # Parse /api/chat response format (different from /api/generate)
                ai_response = response_data.get("message", {}).get("content", "AI analysis unavailable")
                print(f"DEBUG: AI response length: {len(ai_response)} characters")
                # Filter out AI thinking process and return clean content
                cleaned_response = self._filter_ai_thinking_process(ai_response)
                return cleaned_response
            else:
                print(f"DEBUG: Ollama error - Status {response.status_code}: {response.text}")
                return self._create_fallback_content(section_name, context)
                
        except Exception as e:
            print(f"DEBUG: AI analysis failed with exception: {str(e)}")
            return self._create_fallback_content(section_name, context)
    
    def _filter_ai_thinking_process(self, ai_response: str) -> str:
        """Filter out AI thinking process and return clean professional content"""
        import re
        
        # Primary filter: Remove thinking tags (same as ai_chat module)
        cleaned_content = re.sub(r"<think>.*?</think>", "", ai_response, flags=re.DOTALL)
        
        # Additional filters for common AI thinking patterns
        thinking_patterns = [
            # Other thinking tag variations
            r'<thinking>.*?</thinking>',
            r'\[thinking\].*?\[/thinking\]',
            
            # Meta-commentary about user/audience (the specific issue mentioned)
            r'The user is.*?\.(?=\s|\n|$)',
            r'Since the user.*?\.(?=\s|\n|$)',
            r'As the user.*?\.(?=\s|\n|$)',
            r'Given that the user.*?\.(?=\s|\n|$)',
            r'.*senior battery engineer.*language needs to be.*?\.(?=\s|\n|$)',
            r'.*audience.*language.*?\.(?=\s|\n|$)',
            
            # Commentary about requirements/expectations
            r'They want.*?\.(?=\s|\n|$)',
            r'They expect.*?\.(?=\s|\n|$)',
            r'They need.*?\.(?=\s|\n|$)',
            r'.*want.*comprehensive analysis.*?\.(?=\s|\n|$)',
            r'.*expect.*specific insights.*?\.(?=\s|\n|$)',
            r'.*engineering implications.*actionable recommendations.*risk assessments.*?\.(?=\s|\n|$)',
            r'.*comprehensive analysis.*specific insights.*engineering implications.*?\.(?=\s|\n|$)',
            
            # Direct AI reasoning that often appears
            r'^(Okay|Well|Now|So|Let me|Let\'s|I think|I need|I should|Looking at).*?\.(?=\s|\n|$)',
            r'^(First|Next|Then|Finally|In conclusion),?\s.*?\.(?=\s|\n|$)',
            r'^(Based on|Given|From).*?analysis.*?\.(?=\s|\n|$)',
            r'^(This|That).*?(shows|indicates|suggests|means).*?\.(?=\s|\n|$)',
            
            # Conversational elements
            r'I\'ll.*?\.(?=\s|\n|$)',
            r'I\'m.*?\.(?=\s|\n|$)',
            r'I can.*?\.(?=\s|\n|$)',
            r'I will.*?\.(?=\s|\n|$)',
        ]
        
        # Apply additional filters
        for pattern in thinking_patterns:
            cleaned_content = re.sub(pattern, '', cleaned_content, flags=re.MULTILINE | re.IGNORECASE)
        
        # Clean up whitespace
        cleaned_content = re.sub(r'\n\s*\n\s*\n+', '\n\n', cleaned_content)
        cleaned_content = re.sub(r'^\s+', '', cleaned_content, flags=re.MULTILINE)
        cleaned_content = cleaned_content.strip()
        
        # If content is too short after filtering, generate professional summary
        if len(cleaned_content) < 50:
            return self._generate_professional_summary(ai_response)
        
        # Ensure professional formatting
        if cleaned_content and not cleaned_content[0].isupper():
            cleaned_content = cleaned_content[0].upper() + cleaned_content[1:] if len(cleaned_content) > 1 else cleaned_content.upper()
        
        return cleaned_content
    
    def _generate_professional_summary(self, original_content: str) -> str:
        """Generate a professional summary when filtering removes too much content"""
        
        # Extract any numerical values or technical terms that might be useful
        import re
        
        numbers = re.findall(r'\d+\.?\d*\s*(?:Wh|V|A|C|%|kg|W|Hz|mAh|μm|mm)', original_content)
        technical_terms = re.findall(r'\b(?:efficiency|capacity|voltage|current|temperature|energy|power|density|degradation|safety|performance|thermal|electrochemical|lithium|plating|runaway)\b', original_content, re.IGNORECASE)
        
        summary = "Analysis of the simulation data indicates performance characteristics within expected parameters for the battery configuration. "
        
        if numbers:
            summary += f"Key metrics include {', '.join(numbers[:3])}. "
        
        if technical_terms:
            unique_terms = list(set([term.lower() for term in technical_terms[:3]]))
            summary += f"Critical factors for consideration include {', '.join(unique_terms)}. "
        
        summary += "Further detailed analysis is recommended for comprehensive optimization and validation."
        
        return summary
    
    def _create_fallback_section(self, section_name: str, analysis: Dict[str, Any]) -> ReportSection:
        """Create fallback section when AI is unavailable"""
        return ReportSection(
            title=self._get_section_title(section_name),
            content=self._create_fallback_content(section_name, analysis),
            importance=self._get_section_importance(section_name)
        )
    
    def _create_fallback_content(self, section_name: str, context: Any) -> str:
        """Create fallback content when AI is unavailable"""
        
        fallback_templates = {
            "executive_summary": """
            This simulation report provides comprehensive analysis of battery performance under the specified test conditions.
            Key findings include performance metrics, thermal behavior, efficiency characteristics, and safety assessments.
            The simulation results indicate acceptable performance within industry standards for the tested configuration.
            """,
            
            "performance_analysis": """
            The battery demonstrates performance characteristics consistent with the selected model and parameters.
            Energy and power delivery metrics show expected behavior for the specified chemistry and geometry.
            Further analysis of specific performance aspects is recommended for detailed optimization.
            """,
            
            "thermal_analysis": """
            Thermal behavior analysis indicates temperature variations within expected ranges.
            Heat generation and dissipation patterns are consistent with electrochemical and transport processes.
            Temperature management considerations should be evaluated for practical applications.
            """,
            
            "recommendations": """
            Based on the simulation results:
            1. Validate key performance metrics through experimental testing
            2. Consider thermal management requirements for practical implementation  
            3. Optimize parameters identified as most influential on performance
            4. Conduct sensitivity analysis for critical design parameters
            """
        }
        
        return fallback_templates.get(section_name, "Detailed analysis of this section is pending.")
    
    def _get_section_title(self, section_name: str) -> str:
        """Get formatted section title"""
        titles = {
            "executive_summary": "Executive Summary",
            "simulation_overview": "Simulation Overview", 
            "key_findings": "Key Findings",
            "performance_analysis": "Performance Analysis",
            "thermal_analysis": "Thermal Analysis",
            "degradation_assessment": "Degradation Assessment",
            "efficiency_metrics": "Efficiency Metrics",
            "safety_evaluation": "Safety Evaluation",
            "recommendations": "Recommendations",
            "experimental_validation": "Experimental Validation",
            "technical_appendix": "Technical Appendix"
        }
        return titles.get(section_name, section_name.replace('_', ' ').title())
    
    def _get_section_importance(self, section_name: str) -> str:
        """Get section importance level"""
        importance_map = {
            "executive_summary": "critical",
            "key_findings": "critical", 
            "performance_analysis": "high",
            "safety_evaluation": "high",
            "recommendations": "high",
            "thermal_analysis": "medium",
            "efficiency_metrics": "medium",
            "simulation_overview": "medium",
            "experimental_validation": "medium",
            "degradation_assessment": "medium",
            "technical_appendix": "low"
        }
        return importance_map.get(section_name, "medium")
    
    def _extract_section_data(self, section_name: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant data for each section"""
        
        section_data_map = {
            "performance_analysis": analysis.get("performance_metrics", {}),
            "thermal_analysis": analysis.get("thermal_metrics", {}),
            "efficiency_metrics": analysis.get("efficiency_metrics", {}),
            "safety_evaluation": analysis.get("safety_metrics", {}),
            "degradation_assessment": analysis.get("degradation_metrics", {}),
        }
        
        return section_data_map.get(section_name, {})
    
    def _calculate_overall_rating(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall performance rating"""
        
        ratings = {}
        
        # Performance rating
        energy_density = analysis["performance_metrics"].get("energy_density", 0)
        power_density = analysis["performance_metrics"].get("power_density", 0)
        
        perf_score = 0
        if energy_density >= self.performance_thresholds["energy_density"]["excellent"]:
            perf_score += 25
        elif energy_density >= self.performance_thresholds["energy_density"]["good"]:
            perf_score += 20
        elif energy_density >= self.performance_thresholds["energy_density"]["acceptable"]:
            perf_score += 15
        else:
            perf_score += 10
            
        if power_density >= self.performance_thresholds["power_density"]["excellent"]:
            perf_score += 25
        elif power_density >= self.performance_thresholds["power_density"]["good"]:
            perf_score += 20
        elif power_density >= self.performance_thresholds["power_density"]["acceptable"]:
            perf_score += 15
        else:
            perf_score += 10
        
        # Efficiency rating
        efficiency = analysis["efficiency_metrics"].get("round_trip_efficiency", 0)
        if efficiency >= self.performance_thresholds["round_trip_efficiency"]["excellent"]:
            perf_score += 25
        elif efficiency >= self.performance_thresholds["round_trip_efficiency"]["good"]:
            perf_score += 20
        elif efficiency >= self.performance_thresholds["round_trip_efficiency"]["acceptable"]:
            perf_score += 15
        else:
            perf_score += 10
        
        # Safety rating
        safety_rating = analysis["safety_metrics"].get("overall_safety_rating", "Unknown")
        if safety_rating == "Safe":
            perf_score += 25
        elif safety_rating == "Monitor":
            perf_score += 15
        else:
            perf_score += 5
        
        # Overall rating
        if perf_score >= 90:
            overall_rating = "Excellent"
        elif perf_score >= 75:
            overall_rating = "Good"
        elif perf_score >= 60:
            overall_rating = "Acceptable"
        else:
            overall_rating = "Needs Improvement"
        
        return {
            "overall_score": perf_score,
            "overall_rating": overall_rating,
            "category_scores": {
                "performance": "Good",
                "efficiency": "Good", 
                "safety": "Safe",
                "thermal": "Acceptable"
            },
            "recommendations_priority": "High" if perf_score < 70 else "Medium"
        }
    
    def _identify_relevant_charts(self, analysis: Dict[str, Any]) -> List[str]:
        """Identify charts relevant for the report"""
        charts = []
        
        if analysis.get("performance_metrics"):
            charts.extend(["voltage_profile", "power_profile", "energy_profile"])
            
        if analysis.get("thermal_metrics"):
            charts.append("temperature_profile")
            
        if analysis.get("efficiency_metrics"):
            charts.append("efficiency_analysis")
            
        return charts
    
    def export_report(self, report_data: Dict[str, Any], format_type: str = "json") -> str:
        """Export report in specified format"""
        
        if format_type == "json":
            return json.dumps(report_data, indent=2, default=str)
        
        elif format_type == "html":
            return self._generate_html_report(report_data)
        
        elif format_type == "markdown":
            return self._generate_markdown_report(report_data)
        
        else:
            raise ValueError(f"Unsupported report format: {format_type}")
    
    def _generate_html_report(self, report_data):
        from html import escape
        header = escape(json.dumps(report_data["metadata"], indent=2, ensure_ascii=False))
        sections = []
        for section in report_data["sections"].values():
            sections.append("<section><h2>" + escape(section["title"]) + "</h2><pre>" +
                            escape(section["content"]) + "</pre></section>")
        return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
                "<title>Battery simulation report</title><style>body{font:16px system-ui;max-width:960px;margin:32px auto;padding:16px}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>"
                "<h1>Battery Simulation Report</h1><pre>" + header + "</pre>" + "".join(sections) + "</html>")

    def _generate_markdown_report(self, report_data: Dict[str, Any]) -> str:
        """Generate Markdown formatted report"""
        
        md_content = f"""
# Battery Simulation Analysis Report

**Simulation ID:** {report_data['metadata']['simulation_id']}  
**Model:** {report_data['metadata']['model_type']} | **Protocol:** {report_data['metadata']['protocol_type']}  
**Generated:** {report_data['metadata']['generated_at']}  
**Overall Rating:** {report_data['performance_rating']['overall_rating']} ({report_data['performance_rating']['overall_score']}/100)

---

"""
        
        # Add sections
        for section_name, section_data in report_data['sections'].items():
            # Handle both ReportSection objects and dictionaries (after store serialization)
            if isinstance(section_data, dict):
                importance = section_data.get('importance', 'medium')
                title = section_data.get('title', section_name.replace('_', ' ').title())
                content = section_data.get('content', 'Content not available')
            else:
                importance = section_data.importance
                title = section_data.title
                content = section_data.content
                
            priority_indicator = "🔴" if importance == "critical" else "🟡" if importance == "high" else ""
            md_content += f"""
## {priority_indicator} {title}

{content}

---

"""
        
        return md_content


# Helper function to create report generator instance
def create_report_generator() -> AIReportGenerator:
    """Create a new report generator instance"""
    return AIReportGenerator()
