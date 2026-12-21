from abc import ABC, abstractmethod
from ..python_utilities import files as fut

class AbstractOperations(ABC):

    _settings = None

    @classmethod
    @abstractmethod
    def set_settings_default(cls):
        pass


    @classmethod
    def set_settings_filename(cls, filename):
        if fut.target_exists(filename):
            cls._settings = import_json(filename)


    @classmethod
    def set_settings_dict(cls, settings_dict):
        cls._settings = settings_dict


    @classmethod
    def _get_setting(cls, name):
        if cls._settings is not None and name in cls._settings:
            return cls._settings[name]
        else:
            return None


    @staticmethod
    @abstractmethod
    def add_logger_func(logger_func):
        pass


    # Set up operations
    @staticmethod
    def do_operations_setup():
        pass


    # Steps before backup begins
    @staticmethod
    @abstractmethod
    def setup(details):
        pass


    # Check if a backup is needed
    @staticmethod
    @abstractmethod
    def check_need(details):
        pass


    # Check if a backup is safe
    @staticmethod
    @abstractmethod
    def check_safety(details, backup_directory, max_backup_directory_size):
        pass


    # Steps before backup begins if it is not skipped and it is safe
    @staticmethod
    @abstractmethod
    def conditional_setup(details):
        pass


    # Copy the source to a backup
    @staticmethod
    @abstractmethod
    def copy(source, destination):
        pass


    # Steps after backup finishes only if copy is run and no exceptions are raised (regardless of success)
    @staticmethod
    @abstractmethod
    def conditional_cleanup(details):
        pass


    # Steps after backup regardless of whether copy is run and no exceptions are raised
    @staticmethod
    @abstractmethod
    def cleanup(details):
        pass


    # Steps after backup is done regardless of whether copy is run or success and no exceptions are raised
    @staticmethod
    @abstractmethod
    def final(details):
        pass


    # Steps after BackupManager shutdown is started (regardless of exception or graceful stop)
    @staticmethod
    @abstractmethod
    def shutdown(details, exit_code):
        pass


    # Check if the source exists
    @staticmethod
    @abstractmethod
    def src_exists(path):
        pass


    # Check if the destination exists
    @staticmethod
    @abstractmethod
    def dest_exists(path):
        pass


    # Delete a target
    @staticmethod
    @abstractmethod
    def delete_dest(path):
        pass


    # Get the latest timestamp in source
    @staticmethod
    @abstractmethod
    def get_src_mod_time(path, exclusions=None, log_timestamps_after=None):
        pass


    # Get the latest timestamp of the last backup
    @staticmethod
    @abstractmethod
    def get_last_backup_mod_time(path, exclusions, log_timestamps_after=None):
        pass


    # Get a list of backup paths
    @staticmethod
    @abstractmethod
    def get_backup_paths(source, dest_dir):
        pass


    # Get a namedtuple (first, last, next) of relevant backup paths
    @staticmethod
    @abstractmethod
    def get_relevant_backup_paths(source, backup_names, dest_dir):
        pass


    # Calculate the number of backups possible when adjustments are needed
    @staticmethod
    @abstractmethod
    def calculate_num_backups_possible(self, source, backup_filenames, curr_max_num_backups, max_size):
        pass