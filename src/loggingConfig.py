import logging
import sys
from pathlib import Path


def setupLogging(logLevel=logging.INFO):
    """
    Configure logging for the framework
    
    :param logLevel: Base logging level to use for the framework. Default is logging.INFO.
    """

    rootLogger = logging.getLogger()
    rootLogger.setLevel(logging.WARNING)
    rootLogger.handlers.clear()

    consoleHandler = logging.StreamHandler(sys.stdout)
    consoleHandler.setLevel(logLevel)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    consoleHandler.setFormatter(formatter)
    rootLogger.addHandler(consoleHandler)

    srclogger = logging.getLogger("src")
    srclogger.setLevel(logLevel)