from enum import Enum

class ResultCodes(Enum):
    SUCCESS = 0                     # No problems
    BACKUP_ERROR = 101               # Backup operation failed during execution
    BACKUP_SAFETY_FAILURE = 102      # Safety check failed
    SOURCE_CHANGE = 103             # Source changed during backup
    CANNOT_DELETE_BAD_BACKUP = 104  # Corrupt/problematic backup deletion failed
    CANNOT_DELETE_OLD_BACKUP = 105  # Old backup deletion failed
    UNKNOWN = 200                   # Unknown/unspecified error


class StatusCodes(Enum):
    ERROR = -1
    SETTING_UP = 0
    SETUP_COMPLETE = 1
    INACTIVE = 2
    WAITING_FOR_TIMER = 3
    WAITING_FOR_TIMER_AFTER_SKIP = 4
    WAITING_FOR_RETRY = 5
    BACKING_UP = 6
    BACKUP_COMPLETE = 7
    DELETING_OLD_BACKUPS = 8


class ExitCodes(Enum):
    NOT_SET = -1
    CLEAN = 0
    MISSING_SOURCE = 1
    MISSING_DEST = 2
    MISSING_SOURCE_OR_DESTINATION = 3
    UNEXPECTED_ERROR = 4
    BACKUP_FAILURE = 5
    BACKUP_SAFETY_FAILURE = 6
    DELETE_BAD_BACKUP_FAILURE = 7
    DELETE_OLD_BACKUP_FAILURE = 8
    CONTROLLED = 9
    OPERATION_LOADING_FAILURE = 10
    SAFETY_ADJUSTMENT_FAILURE = 11
    LOGGER_SETUP_FAILURE = 12