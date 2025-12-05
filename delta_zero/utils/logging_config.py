"""
SISTEMA DE LOGGING ESTRUTURADO - PROTOCOLO DELTA-ZERO
Logging configurável com suporte a arquivo e console
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
from logging.handlers import RotatingFileHandler


class DeltaZeroLogger:
    """
    Logger centralizado para o sistema Delta-Zero

    Features:
    - Logging estruturado com níveis configuráveis
    - Rotação automática de arquivos
    - Formatação rica para console e arquivo
    - Suporte a contexto de operação (tick, sinal, etc.)
    """

    # Cores ANSI para console
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'
    }

    _instance: Optional['DeltaZeroLogger'] = None

    def __new__(cls, *args, **kwargs):
        """Singleton pattern para garantir uma única instância"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(
        self,
        nome: str = "DeltaZero",
        nivel: str = "INFO",
        log_para_arquivo: bool = True,
        arquivo_log: str = "delta_zero.log",
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        usar_cores: bool = True
    ):
        """
        Inicializa o logger

        Args:
            nome: Nome do logger
            nivel: Nível de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_para_arquivo: Se True, loga também para arquivo
            arquivo_log: Nome do arquivo de log
            max_bytes: Tamanho máximo do arquivo antes de rotacionar
            backup_count: Número de arquivos de backup
            usar_cores: Se True, usa cores ANSI no console
        """
        if self._initialized:
            return

        self.nome = nome
        self.usar_cores = usar_cores
        self.logger = logging.getLogger(nome)
        self.logger.setLevel(getattr(logging, nivel.upper()))

        # Evitar handlers duplicados
        if self.logger.handlers:
            self.logger.handlers.clear()

        # Handler de console
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)

        if usar_cores:
            console_formatter = ColoredFormatter(
                '%(asctime)s | %(levelname)-8s | %(message)s',
                datefmt='%H:%M:%S'
            )
        else:
            console_formatter = logging.Formatter(
                '%(asctime)s | %(levelname)-8s | %(message)s',
                datefmt='%H:%M:%S'
            )

        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

        # Handler de arquivo (se habilitado)
        if log_para_arquivo:
            log_dir = Path("logs")
            log_dir.mkdir(exist_ok=True)

            arquivo_path = log_dir / arquivo_log

            file_handler = RotatingFileHandler(
                arquivo_path,
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)

            file_formatter = logging.Formatter(
                '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)

        self._initialized = True

    def debug(self, msg: str, *args, **kwargs):
        """Log de debug"""
        self.logger.debug(msg, *args, **kwargs)

    def info(self, msg: str, *args, **kwargs):
        """Log de informação"""
        self.logger.info(msg, *args, **kwargs)

    def warning(self, msg: str, *args, **kwargs):
        """Log de aviso"""
        self.logger.warning(msg, *args, **kwargs)

    def error(self, msg: str, *args, **kwargs):
        """Log de erro"""
        self.logger.error(msg, *args, **kwargs)

    def critical(self, msg: str, *args, **kwargs):
        """Log crítico"""
        self.logger.critical(msg, *args, **kwargs)

    def log_tick(self, ativo: str, preco: float, volume: int):
        """Log específico para tick de mercado"""
        self.debug(f"TICK | {ativo} | Preço: {preco:.2f} | Volume: {volume}")

    def log_sinal(self, tipo: str, confianca: str, preco: float):
        """Log específico para sinal gerado"""
        self.info(f"SINAL | Tipo: {tipo} | Confiança: {confianca} | Preço: {preco:.2f}")

    def log_calculo(self, nome: str, valor: float, referencia: Optional[float] = None):
        """Log específico para cálculo realizado"""
        if referencia is not None:
            self.debug(f"CALC | {nome}: {valor:.4f} (ref: {referencia:.4f})")
        else:
            self.debug(f"CALC | {nome}: {valor:.4f}")

    def log_erro_mercado(self, operacao: str, erro: Exception):
        """Log específico para erros de mercado"""
        self.error(f"ERRO MERCADO | {operacao} | {type(erro).__name__}: {str(erro)}")

    def log_validacao(self, campo: str, valido: bool, motivo: str = ""):
        """Log específico para validação"""
        status = "OK" if valido else "FALHA"
        msg = f"VALIDAÇÃO | {campo}: {status}"
        if motivo:
            msg += f" | {motivo}"

        if valido:
            self.debug(msg)
        else:
            self.warning(msg)


class ColoredFormatter(logging.Formatter):
    """Formatter com cores ANSI para console"""

    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'
    }

    def format(self, record):
        # Adicionar cor ao nível
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"

        return super().format(record)


# Instância global do logger
_logger: Optional[DeltaZeroLogger] = None


def get_logger(
    nivel: str = "INFO",
    log_para_arquivo: bool = True,
    arquivo_log: str = "delta_zero.log"
) -> DeltaZeroLogger:
    """
    Obtém instância do logger (singleton)

    Args:
        nivel: Nível de logging
        log_para_arquivo: Se True, loga para arquivo
        arquivo_log: Nome do arquivo de log

    Returns:
        Instância do DeltaZeroLogger
    """
    global _logger
    if _logger is None:
        _logger = DeltaZeroLogger(
            nivel=nivel,
            log_para_arquivo=log_para_arquivo,
            arquivo_log=arquivo_log
        )
    return _logger


def configurar_logging(
    nivel: str = "INFO",
    log_para_arquivo: bool = True,
    arquivo_log: str = "delta_zero.log",
    usar_cores: bool = True
) -> DeltaZeroLogger:
    """
    Configura o sistema de logging

    Args:
        nivel: Nível de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_para_arquivo: Se True, loga também para arquivo
        arquivo_log: Nome do arquivo de log
        usar_cores: Se True, usa cores ANSI no console

    Returns:
        Instância configurada do logger
    """
    global _logger
    # Resetar para reconfigurar
    _logger = None
    DeltaZeroLogger._instance = None

    _logger = DeltaZeroLogger(
        nivel=nivel,
        log_para_arquivo=log_para_arquivo,
        arquivo_log=arquivo_log,
        usar_cores=usar_cores
    )
    return _logger
