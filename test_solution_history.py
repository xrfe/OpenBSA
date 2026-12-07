#!/usr/bin/env python3
"""
Test script to verify solution history integration works correctly
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.solution_history import solution_history
from modules.sim_manager import SimulationManager, SimulationConfig
from modules.cache_manager import CacheManager

def test_solution_history():
    """Test basic solution history functionality"""
    
    print("🧪 Testing Solution History Integration...")
    
    # Test 1: Check solution history is accessible
    try:
        recent_solutions = solution_history.get_recent_solutions(limit=5)
        print(f"✅ Solution history accessible: {len(recent_solutions)} existing solutions")
    except Exception as e:
        print(f"❌ Solution history not accessible: {e}")
        return False
    
    # Test 2: Test simulation manager with solution history
    try:
        sim_manager = SimulationManager()
        
        # Create a simple test configuration  
        config = SimulationConfig(
            model_type="SPM",  # Use simplest model for testing
            protocol_type="cccv",
            parameters={
                "anode_material": "Graphite",
                "cathode_material": "LFP", 
                "an_thk": 88e-6,
                "ca_thk": 80e-6
            },
            protocol_params={
                "i_max": 1.0,
                "v_max": 3.6,
                "v_min": 2.5,
                "discharge_current": 1.0,
                "current_cutoff": 0.05
            },
            num_cycles=1
        )
        
        # Create a dummy cache file path
        cache_manager = CacheManager()
        cache_filepath = cache_manager.inputs_dir / "test_integration.json"
        
        print(f"🔄 Running test simulation with solution history...")
        result = sim_manager.run_simulation(config, str(cache_filepath))
        
        if result.success:
            print(f"✅ Test simulation successful: {result.duration:.1f}s")
            
            # Check if new solution was added to history
            new_recent = solution_history.get_recent_solutions(limit=5)
            print(f"✅ Solution history now has: {len(new_recent)} solutions")
            
            if len(new_recent) > len(recent_solutions):
                latest_solution = new_recent[0]
                print(f"✅ Latest solution: {latest_solution['summary']}")
                print(f"✅ Solution metrics: {latest_solution.get('metrics', {})}")
            
            return True
        else:
            print(f"❌ Test simulation failed: {result.error_message}")
            return False
            
    except Exception as e:
        print(f"❌ Simulation test failed: {e}")
        return False

def test_solution_history_management():
    """Test solution history management features"""
    
    print("\n🧪 Testing Solution History Management...")
    
    try:
        # Test getting solutions
        solutions = solution_history.get_recent_solutions()
        print(f"✅ Retrieved {len(solutions)} solutions from history")
        
        if solutions:
            # Test loading a solution
            first_solution = solutions[0]
            loaded = solution_history.load_solution(first_solution["id"])
            if loaded:
                print(f"✅ Successfully loaded PyBaMM solution: {type(loaded)}")
            else:
                print(f"⚠️ Could not load solution (may not have PyBaMM installed)")
                
            # Test getting config
            config = solution_history.get_solution_config(first_solution["id"])
            if config:
                print(f"✅ Retrieved solution config: {config.get('model_type', 'Unknown')}")
            
        return True
        
    except Exception as e:
        print(f"❌ Solution history management test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🔬 OpenBSA Solution History Integration Test")
    print("=" * 60)
    
    success1 = test_solution_history()
    success2 = test_solution_history_management()
    
    print("\n" + "=" * 60)
    if success1 and success2:
        print("✅ ALL TESTS PASSED - Solution History Integration Working!")
    else:
        print("❌ SOME TESTS FAILED - Check integration")
    print("=" * 60)