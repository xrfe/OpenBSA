#!/usr/bin/env python3
"""
Debug History Solutions button visibility
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def debug_history_button():
    """Debug the History Solutions button"""
    
    print("🔍 Debugging History Solutions Button...")
    
    # Test 1: Check if electrochemical results creates the button
    try:
        from modules.results import create_electrochemical_results
        elec_component = create_electrochemical_results()
        print("✅ Electrochemical results component created")
        
        # Check the structure
        print(f"   Component type: {type(elec_component)}")
        print(f"   Has children: {hasattr(elec_component, 'children')}")
        if hasattr(elec_component, 'children'):
            print(f"   Number of children: {len(elec_component.children)}")
            for i, child in enumerate(elec_component.children):
                print(f"   Child {i}: {type(child)}")
                
    except Exception as e:
        print(f"❌ Error creating electrochemical results: {e}")
        return False
    
    # Test 2: Check the full results accordion
    try:
        from modules.results import create_results_accordion
        accordion = create_results_accordion()
        print("✅ Results accordion created")
        
    except Exception as e:
        print(f"❌ Error creating results accordion: {e}")
        return False
    
    # Test 3: Check if there are any styling issues
    print("\n🎨 Checking Button Styling...")
    print("Button properties:")
    print("   • ID: history-solutions-btn")
    print("   • Color: link")  
    print("   • Size: sm")
    print("   • Text: 📚 History Solutions")
    print("   • Style: fontSize: 14px, fontWeight: 500, marginTop: 8px")
    
    # Test 4: Try creating a simple visible button for comparison
    try:
        import dash_bootstrap_components as dbc
        from dash import html
        
        test_button = html.Div([
            dbc.Button(
                "🔴 TEST BUTTON",
                id="test-btn",
                color="primary",
                size="sm",
                style={"margin": "10px", "backgroundColor": "red"}
            )
        ])
        print("✅ Test button created for comparison")
        
    except Exception as e:
        print(f"❌ Error creating test button: {e}")
        return False
    
    return True

def check_button_in_accordion():
    """Check if the button shows up in the accordion structure"""
    
    print("\n🔍 Checking Button in Accordion Structure...")
    
    try:
        from modules.results import create_results_accordion
        accordion = create_results_accordion()
        
        # Try to access the first accordion item (Electrochemical)
        if hasattr(accordion, 'children') and len(accordion.children) > 0:
            first_item = accordion.children[0]  # Should be electrochemical
            print(f"✅ First accordion item type: {type(first_item)}")
            
            # Try to find the button in the structure
            print("   Searching for History Solutions button...")
            found_button = False
            
            def search_for_button(component, depth=0):
                nonlocal found_button
                indent = "  " * depth
                
                if hasattr(component, 'id') and component.id == "history-solutions-btn":
                    print(f"{indent}🎯 Found History Solutions button!")
                    found_button = True
                    return True
                    
                if hasattr(component, 'children'):
                    if isinstance(component.children, list):
                        for child in component.children:
                            if search_for_button(child, depth + 1):
                                return True
                    else:
                        return search_for_button(component.children, depth + 1)
                        
                return False
            
            search_for_button(accordion)
            
            if found_button:
                print("✅ History Solutions button found in accordion structure!")
            else:
                print("❌ History Solutions button NOT found in accordion structure!")
                
        return found_button
        
    except Exception as e:
        print(f"❌ Error checking accordion structure: {e}")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print("🔍 History Solutions Button Debug")
    print("=" * 70)
    
    success1 = debug_history_button()
    success2 = check_button_in_accordion()
    
    print("\n" + "=" * 70)
    if success1 and success2:
        print("✅ BUTTON STRUCTURE LOOKS CORRECT")
        print("")
        print("🔧 Possible Issues:")
        print("   1. Button might have invisible styling (color: link might be too light)")
        print("   2. Button might be positioned outside visible area")
        print("   3. Accordion might not be expanded to show the button")
        print("   4. CSS conflicts might be hiding the button")
        print("")
        print("💡 Suggested Fix:")
        print("   Try making the button more visible with primary color and bold styling")
    else:
        print("❌ BUTTON STRUCTURE ISSUES FOUND")
    print("=" * 70)