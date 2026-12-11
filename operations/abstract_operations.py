from abc import ABC, abstractmethod
from ..python_utilities import files as fut

class AbstractOperations(ABC):

    _settings = None

    @staticmethod
    @abstractmethod
    def set_settings_default():
        pass


    @staticmethod
    def set_settings_filename(filename):
        if fut.target_exists(filename):
            AbstractOperations._settings = import_json(filename)


    @staticmethod
    def set_settings_dict(settings_dict):
        AbstractOperations._settings = settings_dict


    @staticmethod
    def _get_setting(name):
        if AbstractOperations._settings is not None and name in AbstractOperations._settings:
            return AbstractOperations._settings[name]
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
    def check_safety(details, backup_directory):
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