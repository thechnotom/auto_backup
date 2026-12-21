from ..python_utilities.logger import Logger
from ..python_utilities.files import import_json
from ..python_utilities import files as fut
from ..python_utilities import file_counting as fc
from .abstract_operations import AbstractOperations
from ..SafetyResult import SafetyResult
import shutil
from enum import Enum

class Operations(AbstractOperations):

    _default_logger = Logger.make_generic_logger()
    _loggers = []

    class LoggerLevel(Enum):
        INFO = 0
        DEBUG = 1


    @classmethod
    def set_settings_default(cls):
        cls._settings = import_json(fut.remove_path_leaf(__file__) + "/local_operations_settings.json")


    @classmethod
    def add_logger_func(cls, logger_func):
        cls._loggers.append(logger_func)


    @classmethod
    def _get_logger(cls, preferred_level=None):
        if isinstance(preferred_level, Operations.LoggerLevel):
            preferred_level = preferred_level.value
        elif preferred_level is None:
            preferred_level = next(iter(Operations.LoggerLevel)).value

        try:
            return cls._loggers[preferred_level]
        except IndexError:
            if preferred_level <= 0:
                return _default_logger
            return cls._get_logger(preferred_level.value - 1)


    @classmethod
    def _log(cls, string, preferred_level=None):
        cls._get_logger(preferred_level)(string)


    @classmethod
    def do_operations_setup(cls):
        cls._proportion_limit = cls._get_setting("proportion_limit")


    @staticmethod
    def setup(details):
        Operations._log("Default local setup")


    @staticmethod
    def check_need(details):
        return details.init_mod_timestamp > details.last_mod_timestamp


    @classmethod
    def check_safety(cls, details, backup_directory, max_backup_directory_size):
        source_size = fut.get_target_size(details.src)

        # Check that the source isn't a given proportion of the remaining space
        space_allowance = shutil.disk_usage(backup_directory).free * cls._proportion_limit
        if source_size > space_allowance:
            return SafetyResult(False, f"Source size exceeds the proportion of free space permitted ({cls._proportion_limit}, {space_allowance} bytes)")

        # Check that the backup directory won't exceed the given number of bytes
        if max_backup_directory_size == -1:
            return SafetyResult(True)
        final_backup_dir_size = fut.get_target_size(backup_directory) + source_size
        is_safe = final_backup_dir_size < max_backup_directory_size
        reason = None
        if not is_safe:
            reason = f"Predicted backup directory size of {final_backup_dir_size} bytes exceeds limit of {max_backup_directory_size} bytes"
        return SafetyResult(is_safe, reason)


    @staticmethod
    def conditional_setup(details):
        Operations._log("Default local conditional_setup")


    @staticmethod
    def copy(source, destination):
        return fut.copy(source, destination, Operations._get_logger(Operations.LoggerLevel.INFO))


    @staticmethod
    def conditional_cleanup(details):
        Operations._log("Default local conditional_cleanup")


    @staticmethod
    def cleanup(details):
        Operations._log("Default local cleanup")


    @staticmethod
    def final(details):
        Operations._log("Default local final")


    @staticmethod
    def shutdown(details, exit_code):
        Operations._log("Default local on_shutdown")


    @staticmethod
    def src_exists(path):
        return fut.target_exists(path)


    @staticmethod
    def dest_exists(path):
        return fut.target_exists(path)


    @staticmethod
    def delete_dest(path):
        return fut.delete(path, Operations._get_logger(Operations.LoggerLevel.INFO))


    @staticmethod
    def get_src_mod_time(path, exclusions=None, log_timestamps_after=None):
        return fut.last_modified(str(path), exclusions, True, log_timestamps_after, Operations._get_logger(Operations.LoggerLevel.DEBUG))


    @staticmethod
    def get_last_backup_mod_time(path, exclusions, log_timestamps_after=None):
        return fut.last_modified(str(path), exclusions, True, log_timestamps_after, Operations._get_logger(Operations.LoggerLevel.DEBUG))


    @staticmethod
    def get_backup_paths(source, dest_dir):
        items = fut.get_all_item_paths(dest_dir)
        return fc.get_backup_paths(source, items, do_sorting=True)


    @staticmethod
    def get_relevant_backup_paths(source, backup_names, dest_dir):
        return fc.get_relevant_backup_paths(source, backup_names, dest_dir)


    @staticmethod
    def calculate_num_backups_possible(source, backup_paths, curr_max_num_backups, max_backup_directory_size):
        source_size = fut.get_target_size(source)
        sizes = fut.get_sizes_of_targets_as_list(backup_paths, Operations._get_logger(Operations.LoggerLevel.DEBUG))
        current_size = source_size  # Include source size to account for the need to have it copied before deleting older backups
        for i in range(0, len(backup_paths)):
            index = len(backup_paths) - 1 - i  # Start at the end of the list (the newest backups)
            if sizes[index] >= 0:
                current_size += sizes[index]
                Operations._log(
                    f"After adding \"{backup_paths[index].name}\", current_size: {current_size}",
                    Operations.LoggerLevel.DEBUG
                )
                if current_size > max_backup_directory_size:
                    # We found the point which puts the backup directory over the max size
                    Operations._log(
                        f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, i - 1: {i - 1}",
                        Operations.LoggerLevel.DEBUG
                    )
                    return min(i, curr_max_num_backups)  # i - 1 + 1 since we just went over the limit but we started at 0
            else:
                Operations._log(f"Could not check file size while calculating the number of backups possible: {backup_paths[i]}")
        
        # The current backup directory does not exceed the max size
        Operations._log(f"The current backup directory (including space for a new backup before deletion) does not exceed the maximum permitted size", Operations.LoggerLevel.DEBUG)
        Operations._log(
            f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, len(backup_names): {len(backup_paths)}",
            Operations.LoggerLevel.DEBUG
        )
        return curr_max_num_backups