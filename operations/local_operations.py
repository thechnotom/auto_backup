from ..python_utilities.logger import Logger
from ..python_utilities.files import import_json
from ..python_utilities import files as fut
from ..python_utilities import file_counting as fc
from .abstract_operations import AbstractOperations
from ..SafetyResult import SafetyResult
import shutil
from enum import Enum

class Operations(AbstractOperations):

    __default_logger = Logger.make_generic_logger()
    __loggers = []
    __settings = None
    __proportion_limit = __settings["proportion_limit"]
    __usage_limit = __settings["usage_limit"]


    class LoggerLevel(Enum):
        INFO = 0
        DEBUG = 1


    @staticmethod
    def import_settings(filename=None):
        if filename is None:
            Operations.__settings = import_json(fut.remove_path_leaf(__file__) + "/local_operations_settings.json")
        elif fut.target_exists(filename):
            Operations.__settings = import_json(filename)


    @staticmethod
    def set_settings_dict(settings_dict):
        Operations.__settings = settings_dict


    @staticmethod
    def add_logger_func(logger_func):
        Operations.__loggers.append(logger_func)


    @staticmethod
    def __get_logger(preferred_level):
        if isinstance(preferred_level, Operations.LoggerLevel):
            preferred_level = preferred_level.value

        try:
            return Operations.__loggers[preferred_level]
        except IndexError:
            if preferred_level <= 0:
                return __default_logger
            return Operations.__get_logger(preferred_level.value - 1)


    @staticmethod
    def __log(preferred_level, string):
        Operations.__get_logger(preferred_level)(string)


    @staticmethod
    def setup(details):
        Operations.__log(Operations.LoggerLevel.INFO, "Default local setup")


    @staticmethod
    def check_need(details):
        return details.init_mod_timestamp > details.last_mod_timestamp


    @staticmethod
    def check_safety(details, backup_directory):
        source_size = fut.get_target_size(details.src)

        # Check that the source isn't a given proportion of the remaining space
        space_allowance = shutil.disk_usage(backup_directory).free * Operations.__proportion_limit
        if source_size > space_allowance:
            return SafetyResult(False, f"Source size exceeds the proportion of free space permitted ({Operations.__proportion_limit}, {space_allowance} bytes)")

        # Check that the backup directory won't exceed the given number of bytes
        if Operations.__usage_limit == -1:
            return SafetyResult(True)
        final_backup_dir_size = fut.get_target_size(backup_directory) + source_size
        is_safe = final_backup_dir_size < Operations.__usage_limit
        reason = None
        if not is_safe:
            reason = f"Predicted backup directory size of {final_backup_dir_size} bytes exceeds limit of {Operations.__usage_limit} bytes"
        return SafetyResult(is_safe, reason)


    @staticmethod
    def conditional_setup(details):
        Operations.__log(Operations.LoggerLevel.INFO, "Default local conditional_setup")


    @staticmethod
    def copy(source, destination):
        return fut.copy(source, destination, Operations.__get_logger(Operations.LoggerLevel.INFO))


    @staticmethod
    def conditional_cleanup(details):
        Operations.__log(Operations.LoggerLevel.INFO, "Default local conditional_cleanup")


    @staticmethod
    def cleanup(details):
        Operations.__log(Operations.LoggerLevel.INFO, "Default local cleanup")


    @staticmethod
    def final(details):
        Operations.__log(Operations.LoggerLevel.INFO, "Default local final")


    @staticmethod
    def src_exists(filename):
        return fut.target_exists(filename)


    @staticmethod
    def dest_exists(filename):
        return fut.target_exists(filename)


    @staticmethod
    def delete_dest(filename):
        return fut.delete(filename, Operations.__get_logger(Operations.LoggerLevel.INFO))


    @staticmethod
    def get_src_mod_time(filename, exclusions=None, log_timestamps_after=None):
        return fut.last_modified(filename, exclusions, log_timestamps_after, Operations.__get_logger(Operations.LoggerLevel.DEBUG))


    @staticmethod
    def get_backup_names(source, dest_dir):
        items = fut.get_all_items(dest_dir)
        return fc.get_backup_names(source, items)


    @staticmethod
    def get_relevant_backup_names(source, backup_names, dest_dir):
        return fc.get_relevant_backup_names(source, backup_names, dest_dir)