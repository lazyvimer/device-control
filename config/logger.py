import logging
import json
from logging.handlers import RotatingFileHandler


class JsonFormatter(logging.Formatter):
    """
    自定义 JSON 格式化器
    """

    def format(self, record):
        log_record = {
            "time": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "filename": record.filename,
            "line": record.lineno,
            "msg": record.getMessage(),
            # "name": record.name,
        }
        return json.dumps(log_record, ensure_ascii=False)


def logging_init(log_file='srv_log.json', log_level=logging.INFO):
    """
    初始化日志配置（仅使用一个日志文件，同时打印到控制台）
    :param log_file: 日志文件路径
    :param log_level: 日志级别
    """
    # 创建日志记录器
    logger = logging.getLogger()
    logger.setLevel(log_level)

    # 创建文件处理器
    file_handler = RotatingFileHandler(
        log_file, maxBytes=10 * 1024 * 1024, backupCount=1  # 单个文件最大 10 MB，仅保留一个备份
    )
    file_handler.setLevel(log_level)

    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)

    # 设置 JSON 格式
    formatter = JsonFormatter(datefmt='%Y-%m-%d %H:%M:%S')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # 添加处理器到记录器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)



