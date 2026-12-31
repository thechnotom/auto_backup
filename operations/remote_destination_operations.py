from ..python_utilities.logger import Logger
from ..python_utilities import remote_files as rfut
from ..python_utilities import files as fut
from ..python_utilities import file_counting as fc
from ..python_utilities.files import import_json
from .abstract_operations import AbstractOperations
from ..SafetyResult import SafetyResult

class Operations(AbstractOperations):

    __logger_set = False

    @classmethod
    def set_settings_default(cls):
        cls._settings = import_json(fut.remove_path_leaf(__file__) + "/remote_destination_operations_settings.json")


    @classmethod
    def add_logger_func(cls, logger_func):
        if not Operations.__logger_set:
            cls.__log = logger_func
            Operations.__logger_set = True


    @classmethod
    def do_operations_setup(cls):
        cls.__log = Logger.make_generic_logger()
        cls.__proportion_limit = cls._get_setting("proportion_limit")
        cls.__copy_timeout = cls._get_setting("copy_timeout")
        cls.__get_modification_timestamp_timeout = cls._get_setting("get_modification_timestamp_timeout")
        cls.__remote_manager = rfut.ProcessSSH(
            cls._get_setting("user"),
            cls._get_setting("host"),
            cls._get_setting("default_timeout"),
            cls.__log
        )


    @staticmethod
    def setup(details):
        Operations.__log("Default remote setup")


    @staticmethod
    def check_need(details):
        return details.init_mod_timestamp > details.last_mod_timestamp


    @classmethod
    def check_safety(cls, details, backup_directory, max_backup_directory_size):
        source_size = fut.get_target_size(details.src)

        # Check that the source isn't a given proportion of the remaining space
        space_allowance = Operations.__remote_manager.free_space(backup_directory) * cls.__proportion_limit
        if source_size > space_allowance:
            return SafetyResult(False, f"Source size exceeds the proportion of free space permitted ({cls.__proportion_limit}, {space_allowance} bytes)")

        # Check that the backup directory won't exceed the given number of bytes
        if max_backup_directory_size == -1:
            return SafetyResult(True)
        final_backup_dir_size = Operations.__remote_manager.target_sizes(backup_directory) + source_size
        is_safe = final_backup_dir_size < max_backup_directory_size
        reason = None
        if not is_safe:
            reason = f"Predicted backup directory size of {final_backup_dir_size} bytes exceeds limit of {max_backup_directory_size} bytes"
        return SafetyResult(is_safe, reason)


    @staticmethod
    def conditional_setup(details):
        Operations.__log("Default remote conditional_setup")


    @classmethod
    def copy(cls, source, destination):
        return cls.__remote_manager.copy_to_remote(source, destination, cls.__copy_timeout)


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


    @classmethod
    def dest_exists(cls, path):
        return cls.__remote_manager.exists(path)


    @classmethod
    def delete_dest(cls, path):
        return cls.__remote_manager.delete(path)


    @staticmethod
    def get_src_mod_time(path, exclusions=None, log_timestamps_after=None):
        return fut.last_modified(path, exclusions, True, log_timestamps_after=None)


    @classmethod
    def get_last_backup_mod_time(cls, path, exclusions=None, log_timestamps_after=None):
        return cls.__remote_manager.last_modified(path, exclusions)


    @classmethod
    def get_backup_paths(cls, source, dest_dir):
        items = cls.__remote_manager.ls(dest_dir)
        return fc.get_backup_paths(source, items)


    @staticmethod
    def get_relevant_backup_paths(source, backup_paths, dest_dir):
        return fc.get_relevant_backup_paths(source, backup_paths, dest_dir)


    @staticmethod
    def calculate_num_backups_possible(source, backup_paths, curr_max_num_backups, max_backup_directory_size):
        source_size = fut.get_target_size(source)
        sizes = Operations.__remote_manager.target_sizes(backup_paths, Operations._get_logger(Operations.LoggerLevel.DEBUG))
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
                        f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, i: {i}",
                        Operations.LoggerLevel.DEBUG
                    )
                    return min(i, curr_max_num_backups)  # i - 1 + 1 since we just went over the limit but we started at 0
            else:
                Operations._log(f"Could not check file size while calculating the number of backups possible: {backup_paths[i]}")
        
        # The current backup directory does not exceed the max size
        Operations._log(f"The current backup directory (including space for a new backup before deletion) does not exceed the maximum permitted size", Operations.LoggerLevel.DEBUG)
        Operations._log(
            f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, len(backup_paths): {len(backup_paths)}",
            Operations.LoggerLevel.DEBUG
        )
        return curr_max_num_backups