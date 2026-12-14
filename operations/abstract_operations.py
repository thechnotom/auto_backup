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


    @staticmethod
    def do_operations_setup():
        pass


    @staticmethod
    @abstractmethod
    def setup(details):
        pass


    @staticmethod
    @abstractmethod
    def check_need(details):
        pass


    @staticmethod
    @abstractmethod
    def check_safety(details, backup_directory, max_backup_directory_size):
        pass


    @staticmethod
    @abstractmethod
    def conditional_setup(details):
        pass


    @staticmethod
    @abstractmethod
    def copy(source, destination):
        pass


    @staticmethod
    @abstractmethod
    def conditional_cleanup(details):
        pass


    @staticmethod
    @abstractmethod
    def cleanup(details):
        pass


    @staticmethod
    @abstractmethod
    def final(details):
        pass


    @staticmethod
    @abstractmethod
    def src_exists(filename):
        pass


    @staticmethod
    @abstractmethod
    def dest_exists(filename):
        pass


    @staticmethod
    @abstractmethod
    def delete_dest(filename):
        pass


    @staticmethod
    @abstractmethod
    def get_src_mod_time(filename, exclusions=None, log_timestamps_after=None):
        pass


    @staticmethod
    @abstractmethod
    def get_last_backup_mod_time(filename, exclusions, log_timestamps_after=None):
        pass


    @staticmethod
    @abstractmethod
    def get_backup_names(source, dest_dir):
        pass


    @staticmethod
    @abstractmethod
    def get_relevant_backup_names(source, backup_names, dest_dir):
        pass


    @staticmethod
    @abstractmethod
    def calculate_num_backups_possible(self, source, backup_filenames, curr_max_num_backups, max_size):
        pass