from abc import ABC, abstractmethod
from ..python_utilities import files as fut
from ..python_utilities.logger import Logger
from enum import Enum

class AbstractOperations(ABC):

    class LoggerLevel(Enum):
        INFO = 0
        DEBUG = 1


    def __init__(self):
        self._settings = None
        self._default_logger = Logger.make_generic_logger()
        self._loggers = []


    @abstractmethod
    def set_settings_default(self):
        pass


    def set_settings_filename(self, filename):
        if fut.target_exists(filename):
            self._settings = import_json(filename)


    def set_settings_dict(self, settings_dict):
        self._settings = settings_dict


    def _get_setting(self, name):
        if self._settings is not None and name in self._settings:
            return self._settings[name]
        else:
            return None


    def add_logger_func(self, logger_func):
        self._loggers.append(logger_func)


    def _get_logger(self, preferred_level=None):
        if isinstance(preferred_level, self.LoggerLevel):
            preferred_level = preferred_level.value
        elif preferred_level is None:
            preferred_level = next(iter(self.LoggerLevel)).value

        try:
            return self._loggers[preferred_level]
        except IndexError:
            if preferred_level <= 0:
                return _default_logger
            return self._get_logger(preferred_level.value - 1)


    def _log(self, string, preferred_level=None):
        self._get_logger(preferred_level)(string)


    # Set up operations
    @abstractmethod
    def do_operations_setup(self):
        pass


    # Steps before backup begins
    @abstractmethod
    def setup(self, details):
        pass


    # Check if a backup is needed
    @abstractmethod
    def check_need(self, details):
        pass


    # Check if a backup is safe
    @abstractmethod
    def check_safety(self, details, backup_directory, max_backup_directory_size):
        pass


    # Steps before backup begins if it is not skipped and it is safe
    @abstractmethod
    def conditional_setup(self, details):
        pass


    # Backup the source to a backup
    @abstractmethod
    def backup(self, source, destination):
        pass


    # Steps after backup finishes only if backup is run and no exceptions are raised (regardless of success)
    @abstractmethod
    def conditional_cleanup(self, details):
        pass


    # Steps after backup regardless of whether backup is run and no exceptions are raised
    @abstractmethod
    def cleanup(self, details):
        pass


    # Steps after backup is done regardless of whether backup is run or success and no exceptions are raised
    @abstractmethod
    def final(self, details):
        pass


    # Steps after BackupManager shutdown is started (regardless of exception or graceful stop)
    @abstractmethod
    def shutdown(self, details, exit_code):
        pass


    # Check if the source exists
    @abstractmethod
    def src_exists(self, path):
        pass


    # Check if the destination exists
    @abstractmethod
    def dest_exists(self, path):
        pass


    # Delete a target
    @abstractmethod
    def delete_dest(self, path):
        pass


    # Get the latest timestamp in source
    @abstractmethod
    def get_src_mod_time(self, path, exclusions=None, log_timestamps_after=None):
        pass


    # Get the latest timestamp of the last backup
    @abstractmethod
    def get_last_backup_mod_time(self, path, exclusions, log_timestamps_after=None):
        pass


    # Get a list of backup paths
    @abstractmethod
    def get_backup_paths(self, source, dest_dir):
        pass


    # Get a namedtuple (first, last, next) of relevant backup paths
    @abstractmethod
    def get_relevant_backup_paths(self, source, backup_paths, dest_dir):
        pass


    # Calculate the number of backups possible when adjustments are needed
    @abstractmethod
    def calculate_num_backups_possible(self, source, backup_filenames, curr_max_num_backups, max_size):
        pass