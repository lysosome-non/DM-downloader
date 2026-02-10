"""配置管理模块"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class CrawlerConfig(BaseModel):
    """爬虫配置"""
    max_concurrent_sites: int = 3
    request_timeout: int = 30
    retry_times: int = 3
    retry_delay: int = 2
    user_agent_rotation: bool = True


class RateLimitConfig(BaseModel):
    """频率限制配置"""
    requests_per_second: float = 2.0
    delay_between_chapters: float = 1.5
    delay_variance: float = 0.5
    respect_robots_txt: bool = True


class OutputConfig(BaseModel):
    """输出配置"""
    base_dir: str = "~/Downloads/NovelCrawler"
    format: str = "txt"
    merge_chapters: bool = True
    keep_individual: bool = False
    encoding: str = "utf-8"


class CatalogConfig(BaseModel):
    """目录配置"""
    enabled: bool = True
    organize_by: str = "date"
    create_index: bool = True
    export_formats: list = None
    
    def __init__(self, **data):
        if 'export_formats' not in data or data['export_formats'] is None:
            data['export_formats'] = ["json", "html"]
        super().__init__(**data)


class ProgressConfig(BaseModel):
    """进度显示配置"""
    enabled: bool = True
    refresh_rate: float = 1.0
    show_eta: bool = True
    show_speed: bool = True


class VerificationConfig(BaseModel):
    """人工验证配置"""
    auto_detect: bool = True
    browser: str = "chrome"
    headless: bool = False
    timeout: int = 300


class AdapterConfig(BaseModel):
    """适配器配置"""
    enabled: bool = True
    base_url: str = ""
    name: str = ""
    language: str = "zh-cn"
    verification_required: bool = False


class LoggingConfig(BaseModel):
    """日志配置"""
    level: str = "INFO"
    file: str = "logs/crawler.log"
    max_size: str = "10MB"
    backup_count: int = 5


class Config(BaseModel):
    """主配置类"""
    crawler: CrawlerConfig = Field(default_factory=CrawlerConfig)
    rate_limit: RateLimitConfig = Field(default_factory=RateLimitConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    catalog: CatalogConfig = Field(default_factory=CatalogConfig)
    progress: ProgressConfig = Field(default_factory=ProgressConfig)
    verification: VerificationConfig = Field(default_factory=VerificationConfig)
    adapters: Dict[str, AdapterConfig] = Field(default_factory=dict)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    
    @classmethod
    def from_yaml(cls, filepath: str) -> "Config":
        """从YAML文件加载配置"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        # 处理适配器配置
        if 'adapters' in data:
            adapters_data = data['adapters']
            for key, value in adapters_data.items():
                if isinstance(value, dict):
                    adapters_data[key] = AdapterConfig(**value)
            data['adapters'] = adapters_data
            
        return cls(**data)
    
    def get_output_dir(self) -> Path:
        """获取输出目录"""
        output_dir = Path(self.output.base_dir).expanduser()
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    
    def get_adapter_config(self, name: str) -> Optional[AdapterConfig]:
        """获取适配器配置"""
        return self.adapters.get(name)


def load_config(config_path: Optional[str] = None) -> Config:
    """加载配置
    
    Args:
        config_path: 配置文件路径，如果为None则使用默认配置
        
    Returns:
        Config对象
    """
    if config_path and os.path.exists(config_path):
        return Config.from_yaml(config_path)
    
    # 尝试查找默认配置文件
    default_paths = [
        "config.yaml",
        "config.yml",
        os.path.expanduser("~/.novel_crawler/config.yaml"),
    ]
    
    for path in default_paths:
        if os.path.exists(path):
            return Config.from_yaml(path)
    
    # 返回默认配置
    return Config()