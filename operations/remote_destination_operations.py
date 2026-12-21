from ..python_utilities.logger import Logger
from ..python_utilities import remote_files as rfut
from ..python_utilities import files as fut
from ..python_utilities import file_counting as fc
from ..python_utilities.files import import_json
from .abstract_operations import AbstractOperations
from ..SafetyResult import SafetyResult

class Operations(AbstractOperations):

    __logger_set = False
    __log = Logger.make_generic_logger()

    @staticmethod
    def set_settings_default():
        Operations._settings = import_json(fut.remove_path_leaf(__file__) + "/remote_destination_operations_settings.json")


    @staticmethod
    def add_logger_func(logger_func):
        if not Operations.__logger_set:
            Operations.__log = logger_func
            Operations.__logger_set = True


    @staticmethod
    def do_operations_setup():
        Operations.__copy_timeout = Operations._get_setting("copy_timeout")
        Operations.__get_modification_timestamp_timeout = Operations._get_setting("get_modification_timestamp_timeout")
        Operations.__remote_manager = rfut.ProcessSSH(
            Operations._get_setting("user"),
            Operations._get_setting("host"),
            Operations._get_setting("default_timeout"),
            Operations.__log
        )


    @staticmethod
    def setup(details):
        Operations.__log("Default remote setup")


    @staticmethod
    def check_need(details):
        return details.init_mod_timestamp > details.last_mod_timestamp


    @staticmethod
    def check_safety(details, backup_directory, max_backup_directory_size):
        return SafetyResult(True)


    @staticmethod
    def conditional_setup(details):
        Operations.__log("Default remote conditional_setup")


    @staticmethod
    def copy(source, destination):
        return Operations.__remote_manager.copy_to_remote(source, destination, Operations.__copy_timeout)


    @staticmethod
    def conditional_cleanup(details):
        Operations.__log("Default remote conditional_cleanup")


    @staticmethod
    def cleanup(details):
        Operations.__log("Default remote cleanup")


    @staticmethod
    def final(details):
        Operations.__log("Default remote final")


    @staticmethod
    def shutdown(details, exit_code):
        Operations.__log("Default remote shutdown")


    @staticmethod
    def src_exists(path):
        return fut.target_exists(path)


    @staticmethod
    def dest_exists(path):
        return Operations.__remote_manager.exists(path)


    @staticmethod
    def delete_dest(path):
        return Operations.__remote_manager.delete(path)


    @staticmethod
    def get_src_mod_time(path, exclusions=None, log_timestamps_after=None):
        return fut.last_modified(path, exclusions, True, log_timestamps_after=None)


    @staticmethod
    def get_last_backup_mod_time(path, exclusions=None, log_timestamps_after=None):
        # TODO: implement this properly
        return float("-inf")


    @staticmethod
    def get_backup_paths(source, dest_dir):
        items = Operations.__remote_manager.ls(dest_dir)
        return fc.get_backup_names(source, items)


    @staticmethod
    def get_relevant_backup_paths(source, backup_names, dest_dir):
        return fc.get_relevant_backup_names(source, backup_names, dest_dir)


    @staticmethod
    def calculate_num_backups_possible(source, backup_filenames, curr_max_num_backups, max_backup_directory_size):
        return curr_max_num_backups - 1