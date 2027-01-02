from ..python_utilities.files import import_json
from ..python_utilities import files as fut
from ..python_utilities import file_counting as fc
from .abstract_operations import AbstractOperations
from ..SafetyResult import SafetyResult
import shutil
from enum import Enum

class LocalCopyOperations(AbstractOperations):

    def __init__(self):
        super().__init__()


    def set_settings_default(self):
        self._settings = import_json(fut.remove_path_leaf(__file__) + "/local_copy_operations_settings.json")


    def do_operations_setup(self):
        self._proportion_limit = self._get_setting("proportion_limit")


    def setup(self, details):
        self._log("Default local setup")


    def check_need(self, details):
        return details.init_mod_timestamp > details.last_mod_timestamp


    def check_safety(self, details, backup_directory, max_backup_directory_size):
        source_size = fut.get_target_size(details.src)

        # Check that the source isn't a given proportion of the remaining space
        space_allowance = shutil.disk_usage(backup_directory).free * self._proportion_limit
        if source_size > space_allowance:
            return SafetyResult(False, f"Source size exceeds the proportion of free space permitted ({self._proportion_limit}, {space_allowance} bytes)")

        # Check that the backup directory won't exceed the given number of bytes
        if max_backup_directory_size == -1:
            return SafetyResult(True)
        final_backup_dir_size = fut.get_target_size(backup_directory) + source_size
        is_safe = final_backup_dir_size < max_backup_directory_size
        reason = None
        if not is_safe:
            reason = f"Predicted backup directory size of {final_backup_dir_size} bytes exceeds limit of {max_backup_directory_size} bytes"
        return SafetyResult(is_safe, reason)


    def conditional_setup(self, details):
        self._log("Default local conditional_setup")


    def backup(self, source, destination):
        return fut.copy(source, destination, self._get_logger(self.LoggerLevel.INFO))


    def conditional_cleanup(self, details):
        self._log("Default local conditional_cleanup")


    def cleanup(self, details):
        self._log("Default local cleanup")


    def final(self, details):
        self._log("Default local final")


    def shutdown(self, details, exit_code):
        self._log("Default local on_shutdown")


    def src_exists(self, path):
        return fut.target_exists(path)


    def dest_exists(self, path):
        return fut.target_exists(path)


    def delete_dest(self, path):
        return fut.delete(path, self._get_logger(self.LoggerLevel.INFO))


    def get_src_mod_time(self, path, exclusions=None, log_timestamps_after=None):
        return fut.last_modified(str(path), exclusions, True, log_timestamps_after, self._get_logger(self.LoggerLevel.DEBUG))


    def get_last_backup_mod_time(self, path, exclusions, log_timestamps_after=None):
        return fut.last_modified(str(path), exclusions, True, log_timestamps_after, self._get_logger(self.LoggerLevel.DEBUG))


    def get_backup_paths(self, source, dest_dir):
        items = fut.get_all_item_paths(dest_dir)
        return fc.get_backup_paths(source, items, do_sorting=True)


    def get_relevant_backup_paths(self, source, backup_paths, dest_dir):
        return fc.get_relevant_backup_paths(source, backup_paths, dest_dir)


    def calculate_num_backups_possible(self, source, backup_paths, curr_max_num_backups, max_backup_directory_size):
        source_size = fut.get_target_size(source)
        sizes = fut.get_sizes_of_targets_as_list(backup_paths, self._get_logger(self.LoggerLevel.DEBUG))
        current_size = source_size  # Include source size to account for the need to have it copied before deleting older backups
        for i in range(0, len(backup_paths)):
            index = len(backup_paths) - 1 - i  # Start at the end of the list (the newest backups)
            if sizes[index] >= 0:
                current_size += sizes[index]
                self._log(
                    f"After adding \"{backup_paths[index].name}\", current_size: {current_size}",
                    self.LoggerLevel.DEBUG
                )
                if current_size > max_backup_directory_size:
                    # We found the point which puts the backup directory over the max size
                    self._log(
                        f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, i: {i}",
                        self.LoggerLevel.DEBUG
                    )
                    return min(i, curr_max_num_backups)  # i - 1 + 1 since we just went over the limit but we started at 0
            else:
                self._log(f"Could not check file size while calculating the number of backups possible: {backup_paths[i]}")
        
        # The current backup directory does not exceed the max size
        self._log(f"The current backup directory (including space for a new backup before deletion) does not exceed the maximum permitted size", self.LoggerLevel.DEBUG)
        self._log(
            f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, len(backup_paths): {len(backup_paths)}",
            self.LoggerLevel.DEBUG
        )
        return curr_max_num_backups