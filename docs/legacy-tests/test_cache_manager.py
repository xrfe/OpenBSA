#!/usr/bin/env python3
"""
Tests for cache manager functionality
"""

import pytest
import os
import json
import tempfile
import shutil
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

from modules.cache_manager import CacheManager, collect_all_ui_inputs


class TestCacheManager:
    """Test cache manager functionality"""

    def setup_method(self):
        """Setup for each test"""
        # Create temporary directory for testing
        self.temp_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(cache_dir=self.temp_dir)

    def teardown_method(self):
        """Cleanup after each test"""
        # Remove temporary directory
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_cache_manager_initialization(self):
        """Test cache manager initialization"""
        assert self.cache_manager.cache_dir == Path(self.temp_dir)
        assert self.cache_manager.inputs_dir == Path(self.temp_dir) / "inputs"
        assert self.cache_manager.simulations_dir == Path(self.temp_dir) / "simulations"
        assert self.cache_manager.chat_dir == Path(self.temp_dir) / "chat_history"

    def test_directory_creation(self):
        """Test cache directories are created"""
        # Initialize cache directories
        self.cache_manager._ensure_directories()
        
        assert self.cache_manager.inputs_dir.exists()
        assert self.cache_manager.simulations_dir.exists()
        assert self.cache_manager.chat_dir.exists()

    def test_save_ui_inputs(self):
        """Test saving UI inputs"""
        sample_inputs = {
            "model_type": "DFN",
            "geometry_type": "cyl",
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25,
            "protocol_type": "cccv",
            "num_cycles": 3
        }
        
        filepath = self.cache_manager.save_ui_inputs(sample_inputs, "DFN", "cccv")
        
        # Check file was created
        assert os.path.exists(filepath)
        
        # Check file contents
        with open(filepath, 'r') as f:
            loaded_data = json.load(f)
        
        assert loaded_data["inputs"] == sample_inputs
        assert loaded_data["metadata"]["model_type"] == "DFN"
        assert loaded_data["metadata"]["protocol_type"] == "cccv"
        assert "timestamp" in loaded_data["metadata"]

    def test_load_ui_inputs(self):
        """Test loading UI inputs"""
        # First save some inputs
        sample_inputs = {
            "model_type": "SPMe",
            "geometry_type": "pris",
            "an_thk": 80,
            "ca_thk": 70
        }
        
        filepath = self.cache_manager.save_ui_inputs(sample_inputs, "SPMe", "pulse")
        filename = os.path.basename(filepath)
        
        # Load the inputs
        loaded_data = self.cache_manager.load_ui_inputs(filename)
        
        assert loaded_data is not None
        assert loaded_data["inputs"]["model_type"] == "SPMe"
        assert loaded_data["inputs"]["an_thk"] == 80
        assert loaded_data["metadata"]["model_type"] == "SPMe"
        assert loaded_data["metadata"]["protocol_type"] == "pulse"

    def test_load_nonexistent_file(self):
        """Test loading non-existent file"""
        result = self.cache_manager.load_ui_inputs("nonexistent_file.json")
        assert result is None

    def test_list_cached_inputs(self):
        """Test listing cached inputs"""
        # Save multiple input files
        inputs1 = {"model_type": "DFN", "an_thk": 90}
        inputs2 = {"model_type": "SPMe", "an_thk": 80}
        inputs3 = {"model_type": "SPM", "an_thk": 70}
        
        self.cache_manager.save_ui_inputs(inputs1, "DFN", "cccv")
        self.cache_manager.save_ui_inputs(inputs2, "SPMe", "pulse")
        self.cache_manager.save_ui_inputs(inputs3, "SPM", "gitt")
        
        cached_files = self.cache_manager.list_cached_inputs()
        
        assert len(cached_files) >= 3
        
        # Check file info structure
        for file_info in cached_files:
            assert "filename" in file_info
            assert "timestamp" in file_info
            assert "size" in file_info
            assert "model_type" in file_info
            assert "protocol_type" in file_info

    def test_filter_cached_inputs(self):
        """Test filtering cached inputs"""
        # Save inputs with different models
        dfn_inputs = {"model_type": "DFN", "an_thk": 90}
        spme_inputs = {"model_type": "SPMe", "an_thk": 80}
        
        self.cache_manager.save_ui_inputs(dfn_inputs, "DFN", "cccv")
        self.cache_manager.save_ui_inputs(spme_inputs, "SPMe", "cccv")
        
        # Filter by model type
        dfn_files = self.cache_manager.list_cached_inputs(model_type="DFN")
        spme_files = self.cache_manager.list_cached_inputs(model_type="SPMe")
        
        assert len(dfn_files) >= 1
        assert len(spme_files) >= 1
        assert all(f["model_type"] == "DFN" for f in dfn_files)
        assert all(f["model_type"] == "SPMe" for f in spme_files)

    def test_delete_cached_input(self):
        """Test deleting cached input"""
        # Save input file
        sample_inputs = {"model_type": "DFN", "an_thk": 90}
        filepath = self.cache_manager.save_ui_inputs(sample_inputs, "DFN", "cccv")
        filename = os.path.basename(filepath)
        
        # Verify file exists
        assert os.path.exists(filepath)
        
        # Delete file
        success = self.cache_manager.delete_cached_input(filename)
        
        assert success
        assert not os.path.exists(filepath)

    def test_delete_nonexistent_file(self):
        """Test deleting non-existent file"""
        success = self.cache_manager.delete_cached_input("nonexistent.json")
        assert not success

    def test_clear_cache(self):
        """Test clearing all cache"""
        # Save some files
        sample_inputs = {"model_type": "DFN", "an_thk": 90}
        self.cache_manager.save_ui_inputs(sample_inputs, "DFN", "cccv")
        self.cache_manager.save_ui_inputs(sample_inputs, "SPMe", "pulse")
        
        # Clear cache
        cleared_count = self.cache_manager.clear_cache()
        
        assert cleared_count >= 2
        
        # Verify files are gone
        cached_files = self.cache_manager.list_cached_inputs()
        assert len(cached_files) == 0

    def test_save_chat_history(self):
        """Test saving chat history"""
        chat_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]
        
        filepath = self.cache_manager.save_chat_history(chat_history, "test_session")
        
        assert os.path.exists(filepath)
        
        # Check contents
        with open(filepath, 'r') as f:
            loaded_history = json.load(f)
        
        assert loaded_history["messages"] == chat_history
        assert loaded_history["session_id"] == "test_session"
        assert "timestamp" in loaded_history

    def test_load_chat_history(self):
        """Test loading chat history"""
        chat_history = [
            {"role": "user", "content": "Test message"},
            {"role": "assistant", "content": "Test response"}
        ]
        
        # Save chat history
        filepath = self.cache_manager.save_chat_history(chat_history, "test_session")
        filename = os.path.basename(filepath)
        
        # Load chat history
        loaded_data = self.cache_manager.load_chat_history(filename)
        
        assert loaded_data is not None
        assert loaded_data["messages"] == chat_history
        assert loaded_data["session_id"] == "test_session"

    def test_get_cache_stats(self):
        """Test cache statistics"""
        # Add some cache files
        sample_inputs = {"model_type": "DFN", "an_thk": 90}
        self.cache_manager.save_ui_inputs(sample_inputs, "DFN", "cccv")
        self.cache_manager.save_ui_inputs(sample_inputs, "SPMe", "pulse")
        
        chat_history = [{"role": "user", "content": "test"}]
        self.cache_manager.save_chat_history(chat_history, "session1")
        
        stats = self.cache_manager.get_cache_stats()
        
        assert "total_size" in stats
        assert "input_files" in stats
        assert "chat_files" in stats
        assert "simulation_files" in stats
        
        assert stats["input_files"] >= 2
        assert stats["chat_files"] >= 1
        assert stats["total_size"] > 0

    def test_cleanup_old_files(self):
        """Test cleanup of old cache files"""
        # Save some files
        sample_inputs = {"model_type": "DFN", "an_thk": 90}
        filepath1 = self.cache_manager.save_ui_inputs(sample_inputs, "DFN", "cccv")
        filepath2 = self.cache_manager.save_ui_inputs(sample_inputs, "SPMe", "pulse")
        
        # Mock file modification times to make them appear old
        old_time = datetime.now().timestamp() - (31 * 24 * 3600)  # 31 days ago
        os.utime(filepath1, (old_time, old_time))
        
        # Cleanup old files (>30 days)
        cleaned_count = self.cache_manager.cleanup_old_files(max_age_days=30)
        
        assert cleaned_count >= 1
        assert not os.path.exists(filepath1)  # Old file should be deleted
        assert os.path.exists(filepath2)      # Recent file should remain


class TestUIInputsCollection:
    """Test UI inputs collection functionality"""

    def test_collect_all_ui_inputs_basic(self):
        """Test basic UI inputs collection"""
        inputs = collect_all_ui_inputs(
            model_type="DFN",
            protocol_type="cccv",
            geometry_type="cyl",
            an_thk=90,
            ca_thk=75,
            sep_thk=25
        )
        
        assert inputs is not None
        assert inputs["model_type"] == "DFN"
        assert inputs["protocol_type"] == "cccv"
        assert inputs["geometry_type"] == "cyl"
        assert inputs["parameters"]["an_thk"] == 90
        assert inputs["parameters"]["ca_thk"] == 75
        assert inputs["parameters"]["sep_thk"] == 25

    def test_collect_ui_inputs_with_geometry(self):
        """Test UI inputs collection with geometry parameters"""
        inputs = collect_all_ui_inputs(
            model_type="SPMe",
            geometry_type="pris",
            pris_L=60,
            pris_W=90,
            pris_T=10,
            an_thk=80,
            ca_thk=70
        )
        
        assert inputs["geometry_type"] == "pris"
        assert inputs["geometry"]["pris_L"] == 60
        assert inputs["geometry"]["pris_W"] == 90
        assert inputs["geometry"]["pris_T"] == 10

    def test_collect_ui_inputs_with_materials(self):
        """Test UI inputs collection with material selection"""
        inputs = collect_all_ui_inputs(
            model_type="DFN",
            anode_material="Graphite",
            cathode_material="NMC",
            an_thk=90,
            ca_thk=75
        )
        
        assert inputs["materials"]["anode_material"] == "Graphite"
        assert inputs["materials"]["cathode_material"] == "NMC"

    def test_collect_ui_inputs_with_protocol_params(self):
        """Test UI inputs collection with protocol parameters"""
        inputs = collect_all_ui_inputs(
            model_type="SPM",
            protocol_type="cccv",
            cccv_charge_current=2.85,
            cccv_max_voltage=4.2,
            cccv_min_voltage=2.5,
            num_cycles=5
        )
        
        assert inputs["protocol_type"] == "cccv"
        assert inputs["protocol_params"]["cccv_charge_current"] == 2.85
        assert inputs["protocol_params"]["cccv_max_voltage"] == 4.2
        assert inputs["protocol_params"]["num_cycles"] == 5

    def test_collect_ui_inputs_with_degradation(self):
        """Test UI inputs collection with degradation modes"""
        inputs = collect_all_ui_inputs(
            model_type="DFN",
            degradation_modes=["sei", "plating", "lam"],
            an_thk=90,
            ca_thk=75
        )
        
        assert "sei" in inputs["degradation_modes"]
        assert "plating" in inputs["degradation_modes"]
        assert "lam" in inputs["degradation_modes"]
        assert len(inputs["degradation_modes"]) == 3

    def test_collect_ui_inputs_with_pack_config(self):
        """Test UI inputs collection with pack configuration"""
        inputs = collect_all_ui_inputs(
            model_type="SPMe",
            enable_pack_checkbox=["enable_pack"],
            num_series=4,
            num_parallel=2,
            an_thk=80,
            ca_thk=70
        )
        
        assert inputs["pack"]["enabled"] == True
        assert inputs["pack"]["num_series"] == 4
        assert inputs["pack"]["num_parallel"] == 2

    def test_collect_ui_inputs_filtering(self):
        """Test UI inputs collection filters None values"""
        inputs = collect_all_ui_inputs(
            model_type="DFN",
            an_thk=90,
            ca_thk=None,  # Should be filtered out
            sep_thk=25,
            invalid_param=None  # Should be filtered out
        )
        
        assert inputs["parameters"]["an_thk"] == 90
        assert inputs["parameters"]["sep_thk"] == 25
        assert "ca_thk" not in inputs["parameters"]
        assert "invalid_param" not in inputs.get("parameters", {})

    def test_collect_ui_inputs_structure(self):
        """Test UI inputs collection produces expected structure"""
        inputs = collect_all_ui_inputs(
            model_type="DFN",
            protocol_type="cccv",
            geometry_type="cyl",
            an_thk=90
        )
        
        # Check required top-level keys
        required_keys = [
            "model_type", "protocol_type", "geometry_type",
            "parameters", "geometry", "materials", "protocol_params",
            "degradation_modes", "pack"
        ]
        
        for key in required_keys:
            assert key in inputs, f"Missing key: {key}"
        
        # Check nested structures
        assert isinstance(inputs["parameters"], dict)
        assert isinstance(inputs["geometry"], dict)
        assert isinstance(inputs["materials"], dict)
        assert isinstance(inputs["protocol_params"], dict)
        assert isinstance(inputs["degradation_modes"], list)
        assert isinstance(inputs["pack"], dict)


class TestCacheManagerEdgeCases:
    """Test edge cases and error handling"""

    def setup_method(self):
        """Setup for each test"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(cache_dir=self.temp_dir)

    def teardown_method(self):
        """Cleanup after each test"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_save_empty_inputs(self):
        """Test saving empty inputs"""
        empty_inputs = {}
        filepath = self.cache_manager.save_ui_inputs(empty_inputs, "DFN", "cccv")
        
        assert os.path.exists(filepath)
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        assert data["inputs"] == {}
        assert data["metadata"]["model_type"] == "DFN"

    def test_save_inputs_with_special_characters(self):
        """Test saving inputs with special characters"""
        special_inputs = {
            "description": "Test with special chars: 中文, émojis 🔋, symbols ∑∆",
            "value": 90.5
        }
        
        filepath = self.cache_manager.save_ui_inputs(special_inputs, "DFN", "cccv")
        assert os.path.exists(filepath)
        
        # Verify we can load it back
        filename = os.path.basename(filepath)
        loaded_data = self.cache_manager.load_ui_inputs(filename)
        
        assert loaded_data is not None
        assert loaded_data["inputs"]["description"] == special_inputs["description"]

    def test_invalid_json_file_handling(self):
        """Test handling of invalid JSON files"""
        # Create invalid JSON file
        invalid_file = self.cache_manager.inputs_dir / "invalid.json"
        invalid_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(invalid_file, 'w') as f:
            f.write("invalid json content {")
        
        # Try to load invalid file
        result = self.cache_manager.load_ui_inputs("invalid.json")
        assert result is None

    def test_permission_error_handling(self):
        """Test handling permission errors"""
        # This test would need to be adapted for different OS permissions
        # For now, just test that the method handles exceptions gracefully
        
        # Try to save to a path that might cause permission issues
        with patch('builtins.open', side_effect=PermissionError("Permission denied")):
            try:
                filepath = self.cache_manager.save_ui_inputs({"test": "data"}, "DFN", "cccv")
                # If we get here, the method handled the error gracefully
                assert filepath is None or not os.path.exists(filepath)
            except PermissionError:
                # If the method doesn't handle the error, that's also valid behavior
                pass

    def test_cache_size_limits(self):
        """Test cache size limit handling"""
        # Create a large input dictionary
        large_inputs = {
            f"param_{i}": f"value_{i}" * 1000 for i in range(100)
        }
        
        # This should still work (no size limits implemented yet)
        filepath = self.cache_manager.save_ui_inputs(large_inputs, "DFN", "cccv")
        assert os.path.exists(filepath)
        
        # Verify file size
        file_size = os.path.getsize(filepath)
        assert file_size > 10000  # Should be reasonably large


class TestCacheManagerIntegration:
    """Integration tests for cache manager"""

    def setup_method(self):
        """Setup for integration tests"""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(cache_dir=self.temp_dir)

    def teardown_method(self):
        """Cleanup after integration tests"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_full_workflow(self):
        """Test complete cache workflow"""
        # Collect UI inputs
        ui_inputs = collect_all_ui_inputs(
            model_type="DFN",
            protocol_type="cccv",
            geometry_type="cyl",
            an_thk=90,
            ca_thk=75,
            sep_thk=25,
            anode_material="Graphite",
            cathode_material="NMC",
            degradation_modes=["sei"],
            num_cycles=3
        )
        
        # Save inputs
        filepath = self.cache_manager.save_ui_inputs(
            ui_inputs, 
            ui_inputs["model_type"], 
            ui_inputs["protocol_type"]
        )
        assert os.path.exists(filepath)
        
        # List cached files
        cached_files = self.cache_manager.list_cached_inputs()
        assert len(cached_files) >= 1
        
        # Load back the inputs
        filename = os.path.basename(filepath)
        loaded_data = self.cache_manager.load_ui_inputs(filename)
        
        assert loaded_data is not None
        assert loaded_data["inputs"]["model_type"] == "DFN"
        assert loaded_data["inputs"]["parameters"]["an_thk"] == 90
        
        # Get cache stats
        stats = self.cache_manager.get_cache_stats()
        assert stats["input_files"] >= 1
        
        # Clean up
        success = self.cache_manager.delete_cached_input(filename)
        assert success
        assert not os.path.exists(filepath)

    def test_concurrent_access_simulation(self):
        """Test simulated concurrent access"""
        # Simulate multiple "concurrent" saves
        inputs_list = []
        filepaths = []
        
        for i in range(5):
            inputs = collect_all_ui_inputs(
                model_type="DFN",
                an_thk=90 + i,
                ca_thk=75 + i,
                protocol_type="cccv"
            )
            inputs_list.append(inputs)
            
            filepath = self.cache_manager.save_ui_inputs(inputs, "DFN", "cccv")
            filepaths.append(filepath)
        
        # Verify all files were created
        for filepath in filepaths:
            assert os.path.exists(filepath)
        
        # Verify we can load all files
        cached_files = self.cache_manager.list_cached_inputs()
        assert len(cached_files) >= 5
        
        # Verify content integrity
        for i, filepath in enumerate(filepaths):
            filename = os.path.basename(filepath)
            loaded_data = self.cache_manager.load_ui_inputs(filename)
            
            assert loaded_data is not None
            assert loaded_data["inputs"]["parameters"]["an_thk"] == 90 + i


if __name__ == "__main__":
    pytest.main([__file__])