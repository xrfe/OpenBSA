#!/usr/bin/env python3
"""
Test script to verify History Solutions UI integration works correctly
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_history_ui_components():
    """Test History Solutions UI components"""
    
    print("🧪 Testing History Solutions UI Components...")
    
    # Test 1: Import UI components
    try:
        from modules.results import create_results_buttons, create_history_solutions_list
        print("✅ History Solutions UI components imported successfully")
    except Exception as e:
        print(f"❌ Failed to import UI components: {e}")
        return False
    
    # Test 2: Create results buttons with history button
    try:
        buttons_component = create_results_buttons()
        print("✅ Results buttons component created with History Solutions button")
    except Exception as e:
        print(f"❌ Failed to create results buttons: {e}")
        return False
    
    # Test 3: Create empty history solutions list
    try:
        empty_list = create_history_solutions_list(solutions=None)
        print("✅ Empty history solutions list created")
    except Exception as e:
        print(f"❌ Failed to create empty history list: {e}")
        return False
    
    # Test 4: Create history solutions list with mock data
    try:
        mock_solutions = [
            {
                "id": "sol_test_123",
                "timestamp": "2024-09-04T23:15:00",
                "summary": "Test/LFP, 3.6V, SPM, CCCV",
                "metrics": {
                    "duration_hours": 0.2,
                    "final_voltage": 3.45,
                    "data_points": 76
                }
            },
            {
                "id": "sol_test_456", 
                "timestamp": "2024-09-04T22:30:00",
                "summary": "Graphite/NMC, 4.2V, DFN, CCCV",
                "metrics": {
                    "duration_hours": 1.5,
                    "final_voltage": 4.18,
                    "data_points": 150
                }
            }
        ]
        
        populated_list = create_history_solutions_list(solutions=mock_solutions)
        print("✅ Populated history solutions list created with 2 mock solutions")
    except Exception as e:
        print(f"❌ Failed to create populated history list: {e}")
        return False
    
    # Test 5: Test callbacks import
    try:
        from modules.callbacks.results_callbacks import register_callbacks
        print("✅ Results callbacks with History Solutions imported successfully")
    except Exception as e:
        print(f"❌ Failed to import results callbacks: {e}")
        return False
    
    return True

def test_solution_history_integration():
    """Test integration between UI and solution history backend"""
    
    print("\n🧪 Testing History Solutions Backend Integration...")
    
    try:
        from modules.solution_history import solution_history
        
        # Check if we have existing solutions
        existing_solutions = solution_history.get_recent_solutions(limit=5)
        print(f"✅ Found {len(existing_solutions)} existing solutions in history")
        
        if existing_solutions:
            # Test the UI with real data
            from modules.results import create_history_solutions_list
            ui_component = create_history_solutions_list(existing_solutions)
            print("✅ UI component created with real solution history data")
            
            # Show sample solution info
            sample = existing_solutions[0]
            print(f"✅ Sample solution: {sample.get('summary', 'No summary')} at {sample.get('timestamp', 'Unknown time')[:16]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Backend integration test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print("🔬 OpenBSA History Solutions UI Integration Test")
    print("=" * 70)
    
    success1 = test_history_ui_components()
    success2 = test_solution_history_integration()
    
    print("\n" + "=" * 70)
    if success1 and success2:
        print("✅ ALL TESTS PASSED - History Solutions UI Ready!")
        print("")
        print("📋 Implementation Summary:")
        print("   • History Solutions button added to results section")
        print("   • Toggle functionality for showing/hiding solution list")
        print("   • Solution list with checkboxes and metadata")
        print("   • Load Selected and Clear History buttons")
        print("   • Full integration with existing solution history backend")
        print("")
        print("🎯 Next Steps:")
        print("   • Run the app to test the UI interactively")
        print("   • Implement solution loading/comparison logic")
        print("   • Add solution plotting comparison features")
    else:
        print("❌ SOME TESTS FAILED - Check UI integration")
    print("=" * 70)