from ..python_utilities.logger import Logger
from ..python_utilities import remote_files as rfut
from ..python_utilities import files as fut
from ..python_utilities import file_counting as fc
from ..python_utilities.files import import_json
from .abstract_operations import AbstractOperations
from ..SafetyResult import SafetyResult

class RemoteCopyDestinationOperations(AbstractOperations):

    def __init__(self):
        super().__init__()
        self.__logger_set = False


    def set_settings_default(self):
        self._settings = import_json(fut.remove_path_leaf(__file__) + "/remote_copy_destination_operations_settings.json")


    def add_logger_func(self, logger_func):
        if not Operations.__logger_set:
            self.__log = logger_func
            self.__logger_set = True


    def do_operations_setup(self):
        self.__proportion_limit = self._get_setting("proportion_limit")
        self.__copy_timeout = self._get_setting("copy_timeout")
        self.__get_modification_timestamp_timeout = self._get_setting("get_modification_timestamp_timeout")
        self.__remote_manager = rfut.ProcessSSH(
            self._get_setting("user"),
            self._get_setting("host"),
            self._get_setting("default_timeout"),
            self.__log
        )


    def setup(self, details):
        self.__log("Default remote setup")


    def check_need(self, details):
        return details.init_mod_timestamp > details.last_mod_timestamp


    def check_safety(self, details, backup_directory, max_backup_directory_size):
        source_size = fut.get_target_size(details.src)

        # Check that the source isn't a given proportion of the remaining space
        space_allowance = Operations.__remote_manager.free_space(backup_directory) * self.__proportion_limit
        if source_size > space_allowance:
            return SafetyResult(False, f"Source size exceeds the proportion of free space permitted ({self.__proportion_limit}, {space_allowance} bytes)")

        # Check that the backup directory won't exceed the given number of bytes
        if max_backup_directory_size == -1:
            return SafetyResult(True)
        final_backup_dir_size = Operations.__remote_manager.target_size(backup_directory) + source_size
        is_safe = final_backup_dir_size < max_backup_directory_size
        reason = None
        if not is_safe:
            reason = f"Predicted backup directory size of {final_backup_dir_size} bytes exceeds limit of {max_backup_directory_size} bytes"
        return SafetyResult(is_safe, reason)


    def conditional_setup(self, details):
        self.__log("Default remote conditional_setup")


    def copy(self, source, destination):
        return self.__remote_manager.copy_to_remote(source, destination, self.__copy_timeout)


    def conditional_cleanup(self, details):
        self.__log("Default remote conditional_cleanup")


    def cleanup(self, details):
        self.__log("Default remote cleanup")


    def final(self, details):
        self.__log("Default remote final")


    def shutdown(self, details, exit_code):
        self.__log("Default remote shutdown")


    def src_exists(self, path):
        return fut.target_exists(path)


    def dest_exists(self, path):
        return self.__remote_manager.exists(path)


    def delete_dest(self, path):
        return self.__remote_manager.delete(path)


    def get_src_mod_time(self, path, exclusions=None, log_timestamps_after=None):
        return fut.last_modified(path, exclusions, True, log_timestamps_after=None)


    def get_last_backup_mod_time(self, path, exclusions=None, log_timestamps_after=None):
        return self.__remote_manager.last_modified(path, exclusions)


    def get_backup_paths(self, source, dest_dir):
        items = self.__remote_manager.ls(dest_dir)
        return fc.get_backup_paths(source, items)


    def get_relevant_backup_paths(self, source, backup_paths, dest_dir):
        return fc.get_relevant_backup_paths(source, backup_paths, dest_dir)


    def calculate_num_backups_possible(self, source, backup_paths, curr_max_num_backups, max_backup_directory_size):
        source_size = fut.get_target_size(source)
        sizes = self.__remote_manager.target_sizes(backup_paths)
        current_size = source_size  # Include source size to account for the need to have it copied before deleting older backups
        for i in range(0, len(backup_paths)):
            index = len(backup_paths) - 1 - i  # Start at the end of the list (the newest backups)
            if sizes[index] >= 0:
                current_size += sizes[index]
                self.__log(f"After adding \"{backup_paths[index].name}\", current_size: {current_size}")
                if current_size > max_backup_directory_size:
                    # We found the point which puts the backup directory over the max size
                    self.__log(f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, i: {i}")
                    return min(i, curr_max_num_backups)  # i - 1 + 1 since we just went over the limit but we started at 0
            else:
                self.__log(f"Could not check file size while calculating the number of backups possible: {backup_paths[i]}")
        
        # The current backup directory does not exceed the max size
        self.__log(f"The current backup directory (including space for a new backup before deletion) does not exceed the maximum permitted size")
        self.__log(f"current_size: {current_size}, curr_max_num_backups: {curr_max_num_backups}, max_backup_directory_size: {max_backup_directory_size}, len(backup_paths): {len(backup_paths)}")
        return curr_max_num_backups