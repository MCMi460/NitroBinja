# Binary Ninja
from binaryninja import log_info  as info
from binaryninja import log_debug as debug
from binaryninja import log_warn  as warn
from binaryninja import log_error as error
from binaryninja import log_alert as alert
# Python
from typing      import Any

# Global logger
LOG_PREFIX:str = "NitroBinja: "

def log_info(text:Any, *args, **kwargs) -> None:
    info("%s%s" % (LOG_PREFIX, text), *args, **kwargs)
def log_debug(text:Any, *args, **kwargs) -> None:
    debug("%s%s" % (LOG_PREFIX, text), *args, **kwargs)
def log_warn(text:Any, *args, **kwargs) -> None:
    warn("%s%s" % (LOG_PREFIX, text), *args, **kwargs)
def log_error(text:Any, *args, **kwargs) -> None:
    error("%s%s" % (LOG_PREFIX, text), *args, **kwargs)
def log_alert(text:Any, *args, **kwargs) -> None:
    alert("%s%s" % (LOG_PREFIX, text), *args, **kwargs)
