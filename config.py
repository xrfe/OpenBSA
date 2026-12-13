# Copyright (c) 2025, Lang Xia
# All rights reserved.
#
# This file is part of the Open Battery Simulation Agent (OpenBSA) project.
# It is licensed under the BSD 3-Clause License;
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License in the LICENSE file in the project root.
#!/usr/bin/env python3
"""
Configuration management for OpenBSA (Open Battery Simulation Agent)
Environment-based settings for caching, Ollama, simulation, and other services
"""

import os
import logging
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from pathlib import Path


@dataclass
class Config:
    """Base application configuration"""
    
    # Application metadata
    APP_NAME: str = "OpenBSA"
    APP_VERSION: str = __import__("constants").__version__
    
    # Development settings
    DEBUG: bool = False
    HOST: str = "127.0.0.1"
    PORT: int = 8050
    
    # Caching configuration
    CACHE_TYPE: str = "simple"  # "simple", "redis", "filesystem"
    CACHE_DEFAULT_TIMEOUT: int = 300  # 5 minutes
    CACHE_LONG_TIMEOUT: int = 3600   # 1 hour for heavy computations
    REDIS_URL: Optional[str] = None
    CACHE_DIR: str = "cache"
    
    # AI Chat settings
    OLLAMA_HOST: str = "localhost"
    OLLAMA_PORT: int = 11434
    OLLAMA_MODEL: str = "qwen3:1.7b"  # Updated to match installed model
    OLLAMA_TIMEOUT: int = 180
    OLLAMA_STREAM: bool = True
    OLLAMA_TEMPERATURE: float = 0.7
    OLLAMA_MAX_TOKENS: int = 2048
    
    # Simulation settings
    MAX_SIMULATION_TIME: int = 600      # seconds
    MAX_DATA_POINTS: int = 10000
    SIMULATION_WORKERS: int = 1         # Number of parallel simulations
    ENABLE_DUMMY_SIMULATION: bool = False # Fallback for development
    
    # Validation settings
    STRICT_VALIDATION: bool = True      # Enforce strict parameter validation
    AUTO_SUGGEST_FIXES: bool = True     # Enable automatic parameter suggestions
    
    # File and directory paths
    BASE_DIR: Path = field(default_factory=lambda: Path.cwd().resolve())
    ASSETS_PATH: str = "assets"
    CACHE_DIR_PATH: Path = field(default_factory=lambda: Path("cache"))
    CHAT_HISTORY_DIR: Path = field(default_factory=lambda: Path("cache/chat_history"))
    LOGS_DIR: Path = field(default_factory=lambda: Path("logs"))
    BUFFER_FILE: str = "buffer.txt"
    FLAG_FILE: str = "in_progress.flag"
    
    # Export settings
    EXPORT_FORMATS: List[str] = field(default_factory=lambda: ["png", "svg", "pdf", "html"])
    DEFAULT_EXPORT_DPI: int = 300
    MAX_EXPORT_SIZE: tuple = (3840, 2160)  # 4K resolution
    
    # Security
    SECRET_KEY: Optional[str] = None
    ENABLE_CORS: bool = False
    ALLOWED_ORIGINS: List[str] = field(default_factory=list)
    
    # Performance settings  
    MAX_MEMORY_MB: int = 4096          # Maximum memory usage
    ENABLE_PROFILING: bool = False     # Enable performance profiling
    
    # Logging configuration
    LOG_LEVEL: str = "WARNING"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ENABLE_STRUCTURED_LOGGING: bool = False
    
    # Feature flags
    ENABLE_AI_CHAT: bool = True
    ENABLE_ADVANCED_VALIDATION: bool = True
    ENABLE_PACK_SIMULATION: bool = True
    ENABLE_REAL_TIME_VALIDATION: bool = True
    ENABLE_PARAMETER_SUGGESTIONS: bool = True
    
    def __post_init__(self):
        """Post-initialization setup"""
        # Create necessary directories
        self.CACHE_DIR_PATH.mkdir(exist_ok=True)
        self.CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        self.LOGS_DIR.mkdir(exist_ok=True)
        
        # Set up logging level
        if hasattr(logging, self.LOG_LEVEL.upper()):
            logging.getLogger().setLevel(getattr(logging, self.LOG_LEVEL.upper()))


@dataclass
class DevelopmentConfig(Config):
    """Development configuration with enhanced debugging"""
    DEBUG: bool = False
    CACHE_TYPE: str = "simple"
    LOG_LEVEL: str = "DEBUG"
    ENABLE_PROFILING: bool = True
    ENABLE_DUMMY_SIMULATION: bool = False
    
    # Development-specific AI settings
    OLLAMA_TIMEOUT: int = 60  # Shorter timeout for development
    
    # Development feature flags
    ENABLE_REAL_TIME_VALIDATION: bool = True
    STRICT_VALIDATION: bool = False  # More lenient for development


@dataclass  
class ProductionConfig(Config):
    """Production configuration with security and performance optimizations"""
    DEBUG: bool = False
    CACHE_TYPE: str = "redis"
    HOST: str = "0.0.0.0"
    
    # Environment-based overrides
    PORT: int = field(default_factory=lambda: int(os.getenv("PORT", 8050)))
    REDIS_URL: Optional[str] = field(default_factory=lambda: os.getenv("REDIS_URL"))
    SECRET_KEY: Optional[str] = field(default_factory=lambda: os.getenv("SECRET_KEY"))
    
    # Production AI settings
    OLLAMA_HOST: str = field(default_factory=lambda: os.getenv("OLLAMA_HOST", "localhost"))
    OLLAMA_PORT: int = field(default_factory=lambda: int(os.getenv("OLLAMA_PORT", 11434)))
    OLLAMA_MODEL: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"))
    
    # Production performance settings
    SIMULATION_WORKERS: int = field(default_factory=lambda: int(os.getenv("SIMULATION_WORKERS", 2)))
    MAX_MEMORY_MB: int = field(default_factory=lambda: int(os.getenv("MAX_MEMORY_MB", 8192)))
    
    # Production security
    ENABLE_CORS: bool = field(default_factory=lambda: os.getenv("ENABLE_CORS", "false").lower() == "true")
    ALLOWED_ORIGINS: List[str] = field(default_factory=lambda: os.getenv("ALLOWED_ORIGINS", "").split(",") if os.getenv("ALLOWED_ORIGINS") else [])
    
    # Production logging
    LOG_LEVEL: str = "INFO"
    ENABLE_STRUCTURED_LOGGING: bool = True
    
    # Production features
    ENABLE_DUMMY_SIMULATION: bool = False
    STRICT_VALIDATION: bool = True


@dataclass
class TestConfig(Config):
    """Testing configuration with mocks and simplified settings"""
    DEBUG: bool = True
    CACHE_TYPE: str = "simple"
    LOG_LEVEL: str = "WARNING"  # Reduce test noise
    
    # Testing-specific settings
    OLLAMA_HOST: str = "mock"  # Use mock for testing
    ENABLE_AI_CHAT: bool = False  # Disable AI for most tests
    ENABLE_DUMMY_SIMULATION: bool = False
    
    # Faster timeouts for testing
    CACHE_DEFAULT_TIMEOUT: int = 60
    MAX_SIMULATION_TIME: int = 30
    OLLAMA_TIMEOUT: int = 10
    
    # Testing feature flags
    STRICT_VALIDATION: bool = False  # More lenient for testing
    ENABLE_PROFILING: bool = False


@dataclass
class DockerConfig(ProductionConfig):
    """Docker-specific configuration"""
    HOST: str = "0.0.0.0"  # Required for Docker networking
    CACHE_TYPE: str = "filesystem"  # The workstation image persists its SQLite and file store.
    
    # Docker-optimized settings
    SIMULATION_WORKERS: int = 1  # Conservative for containers
    MAX_MEMORY_MB: int = 2048    # Conservative for containers


def get_config() -> Config:
    """Get configuration based on environment with better detection"""
    env = os.getenv("FLASK_ENV", os.getenv("ENVIRONMENT", "development")).lower()
    
    # Check for Docker environment
    if os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER"):
        return DockerConfig()
    elif env in ["production", "prod"]:
        return ProductionConfig()
    elif env in ["testing", "test"]:
        return TestConfig()
    else:
        return DevelopmentConfig()


def get_ollama_url(config: Config) -> str:
    """Get full Ollama API URL with proper formatting"""
    if config.OLLAMA_HOST == "mock":
        return "mock://localhost"
    return f"http://{config.OLLAMA_HOST}:{config.OLLAMA_PORT}"


def get_buffer_file_path(config: Config, session_id: str = None) -> Path:
    """Get absolute path to buffer file in chat history directory with daily timestamp"""
    from datetime import datetime
    
    chat_dir = config.CHAT_HISTORY_DIR if config.CHAT_HISTORY_DIR.is_absolute() else config.BASE_DIR / config.CHAT_HISTORY_DIR
    
    if session_id is None:
        # Generate daily session ID
        timestamp = datetime.now().strftime("%Y%m%d")
        session_id = f"session_{timestamp}"
    
    return chat_dir / f"buffer_{session_id}.txt"


def get_flag_file_path(config: Config, session_id: str = None) -> Path:
    """Get absolute path to flag file in chat history directory with daily timestamp"""
    from datetime import datetime
    
    chat_dir = config.CHAT_HISTORY_DIR if config.CHAT_HISTORY_DIR.is_absolute() else config.BASE_DIR / config.CHAT_HISTORY_DIR
    
    if session_id is None:
        # Generate daily session ID
        timestamp = datetime.now().strftime("%Y%m%d")
        session_id = f"session_{timestamp}"
    
    return chat_dir / f"flag_{session_id}.flag"


def get_cache_dir_path(config: Config) -> Path:
    """Get absolute path to cache directory"""
    return config.BASE_DIR / config.CACHE_DIR


def get_logs_dir_path(config: Config) -> Path:
    """Get absolute path to logs directory"""
    return config.LOGS_DIR if config.LOGS_DIR.is_absolute() else config.BASE_DIR / config.LOGS_DIR


def get_chat_history_dir_path(config: Config) -> Path:
    """Get absolute path to chat history directory"""
    return config.CHAT_HISTORY_DIR if config.CHAT_HISTORY_DIR.is_absolute() else config.BASE_DIR / config.CHAT_HISTORY_DIR


def clear_chat_history(config: Config, clear_all: bool = False) -> int:
    """Clear chat history files
    
    Args:
        config: Configuration object
        clear_all: If True, clear all history. If False, clear only today's history
        
    Returns:
        Number of files deleted
    """
    from datetime import datetime
    import glob
    
    chat_dir = get_chat_history_dir_path(config)
    deleted_count = 0
    
    if clear_all:
        # Delete all buffer and flag files
        pattern = str(chat_dir / "buffer_*.txt")
        for file_path in glob.glob(pattern):
            try:
                Path(file_path).unlink()
                deleted_count += 1
            except Exception as e:
                print(f"Error deleting {file_path}: {e}")
                
        pattern = str(chat_dir / "flag_*.flag") 
        for file_path in glob.glob(pattern):
            try:
                Path(file_path).unlink()
                deleted_count += 1
            except Exception as e:
                print(f"Error deleting {file_path}: {e}")
    else:
        # Delete only today's files
        today = datetime.now().strftime("%Y%m%d")
        today_session = f"session_{today}"
        
        # Delete today's buffer file
        buffer_file = chat_dir / f"buffer_{today_session}.txt"
        if buffer_file.exists():
            try:
                buffer_file.unlink()
                deleted_count += 1
            except Exception as e:
                print(f"Error deleting {buffer_file}: {e}")
        
        # Delete today's flag file
        flag_file = chat_dir / f"flag_{today_session}.flag"
        if flag_file.exists():
            try:
                flag_file.unlink()
                deleted_count += 1
            except Exception as e:
                print(f"Error deleting {flag_file}: {e}")
    
    return deleted_count


def setup_logging(config: Config) -> None:
    """Set up logging configuration based on config"""
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    
    if config.ENABLE_STRUCTURED_LOGGING:
        # Use structured logging for production
        try:
            import structlog
            structlog.configure(
                processors=[
                    structlog.stdlib.filter_by_level,
                    structlog.stdlib.add_logger_name,
                    structlog.stdlib.add_log_level,
                    structlog.stdlib.PositionalArgumentsFormatter(),
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.processors.StackInfoRenderer(),
                    structlog.processors.format_exc_info,
                    structlog.processors.JSONRenderer()
                ],
                context_class=dict,
                logger_factory=structlog.stdlib.LoggerFactory(),
                wrapper_class=structlog.stdlib.BoundLogger,
                cache_logger_on_first_use=True,
            )
        except ImportError:
            # Fallback to standard logging
            pass
    
    # Configure standard logging
    logging.basicConfig(
        level=log_level,
        format=config.LOG_FORMAT,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(get_logs_dir_path(config) / "openbsa.log")
        ]
    )
    # Keep lifecycle diagnostics available at the ordinary workstation log level.
    logging.getLogger("openbsa.jobs").setLevel(logging.INFO)
    
    # Silence noisy third-party loggers
    logging.getLogger('watchdog').setLevel(logging.ERROR)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)


def validate_config(config: Config) -> List[str]:
    """Validate configuration and return any issues"""
    issues = []
    
    # Check required settings
    if config.SECRET_KEY is None and isinstance(config, ProductionConfig) and not isinstance(config, DockerConfig):
        issues.append("SECRET_KEY must be set in production")
    
    if config.CACHE_TYPE == "redis" and not config.REDIS_URL:
        issues.append("REDIS_URL must be set when using Redis cache")
    
    # Check AI settings if enabled
    if config.ENABLE_AI_CHAT and config.OLLAMA_HOST != "mock":
        if not config.OLLAMA_MODEL:
            issues.append("OLLAMA_MODEL must be specified when AI chat is enabled")
    
    # Check paths exist
    if not config.BASE_DIR.exists():
        issues.append(f"Base directory does not exist: {config.BASE_DIR}")
    
    return issues


# Export main configuration getter for easy imports
__all__ = [
    "Config", 
    "DevelopmentConfig", 
    "ProductionConfig", 
    "TestConfig", 
    "DockerConfig",
    "get_config", 
    "get_ollama_url", 
    "get_buffer_file_path",
    "get_flag_file_path", 
    "get_chat_history_dir_path",
    "clear_chat_history",
    "validate_config",
    "setup_logging"
]
