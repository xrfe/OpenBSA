"""Original simulation button presentation, backed by the shared worker queue."""
from dash import html


def content(status):
    if status in ("running","queued","cancelling"):
        text = {"running":"Running Simulation...","queued":"Queued Simulation...","cancelling":"Cancelling Simulation..."}[status]
        return [html.Span("⏳",style={"marginRight":"8px","animation":"spin 2s linear infinite","display":"inline-block"}),text]
    icon,text = {"completed":("✅","Simulation Complete!"),"warnings":("⚠️","Complete with Warnings"),
                 "cancelled":("🛑","Simulation Cancelled"),"failed":("❌","Failed! Change inputs to Retry")}[status]
    return [html.Span(icon,style={"marginRight":"8px","fontSize":"16px"}),text]


def appearance(label):
    text = str(label)
    running = any(word in text for word in ("Running","Queued","Cancelling"))
    if running:
        color,shadow = "#f59e0b","0 2px 8px rgba(245,158,11,0.4)"
    elif "Cancelled" in text:
        color,shadow = "#6c757d","0 2px 4px rgba(108,117,125,0.3)"
    elif "Warnings" in text:
        color,shadow = "#f59e0b","0 2px 4px rgba(245,158,11,0.3)"
    elif "Complete" in text:
        color,shadow = "#198754","0 2px 4px rgba(25,135,84,0.3)"
    elif "Failed" in text or "Error" in text:
        color,shadow = "#dc3545","0 2px 4px rgba(220,53,69,0.3)"
    else:
        color,shadow = "#0d6efd","0 2px 4px rgba(13,110,253,0.2)"
    style = {"borderRadius":"8px","fontWeight":"600","fontSize":"16px","padding":"14px 28px",
             "backgroundColor":color,"border":"none","boxShadow":shadow,"color":"white","transition":"all 0.3s ease"}
    style["--simulation-button-background"] = color
    if running:
        style.update(position="relative",overflow="hidden",animation="pulse 2s ease-in-out infinite")
    return style,"Double-click, or press Enter/Space/Escape while focused, to cancel simulation" if running else "Change a configuration field to run again" if "▶️" not in text else ""
