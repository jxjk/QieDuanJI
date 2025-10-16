"""
数据库管理
"""

import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.exc import SQLAlchemyError

from config.settings import AppConfig
from .models import Base

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, config: AppConfig = None):
        self.config = config or AppConfig()
        self.engine = None
        self.session_factory = None
        self.Session = None
        self.logger = logging.getLogger(__name__)
    
    def initialize(self) -> bool:
        """初始化数据库连接"""
        try:
            # 创建数据库连接字符串
            db_config = self.config.database
            connection_string = (
                f"postgresql://{db_config.username}:{db_config.password}"
                f"@{db_config.host}:{db_config.port}/{db_config.database}"
            )
            
            # 创建引擎
            self.engine = create_engine(
                connection_string,
                pool_size=db_config.pool_size,
                echo=db_config.echo_sql
            )
            
            # 创建会话工厂
            self.session_factory = sessionmaker(bind=self.engine)
            self.Session = scoped_session(self.session_factory)
            
            # 创建表
            self._create_tables()
            
            self.logger.info("数据库初始化成功")
            return True
            
        except SQLAlchemyError as e:
            self.logger.error(f"数据库初始化失败: {str(e)}")
            return False
    
    def _create_tables(self):
        """创建数据库表"""
        try:
            Base.metadata.create_all(self.engine)
            self.logger.info("数据库表创建/检查完成")
        except SQLAlchemyError as e:
            self.logger.error(f"创建数据库表失败: {str(e)}")
            raise
    
    def get_session(self):
        """获取数据库会话"""
        if not self.Session:
            raise RuntimeError("数据库未初始化")
        return self.Session()
    
    def close(self):
        """关闭数据库连接"""
        if self.engine:
            self.engine.dispose()
            self.logger.info("数据库连接已关闭")
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            session = self.get_session()
            session.execute("SELECT 1")
            session.close()
            return True
        except SQLAlchemyError as e:
            self.logger.error(f"数据库连接测试失败: {str(e)}")
            return False
