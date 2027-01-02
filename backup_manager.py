from .python_utilities import logger as lg
from .python_utilities import strings as sut
from .BackupDetails import BackupDetails
from .constants import ResultCodes as rc
from .constants import StatusCodes as sc
from .constants import ExitCodes as ec
from .operations.local_copy_operations import Operations as DefaultOperations
from .DeletionResult import DeletionResult
import sys
import threading
import time
import importlib.util
import pathlib
import inspect


class BackupManager():

    def __init__(
        self,
        src,
        dest_dir,
        name=None,
        max_num_backups=5,
        max_backup_directory_size=1000000000,
        backup_time=300,
        backup_consistency_failure_retry_time=30,
        backup_safety_failure_retry_time=5,
        immediately_backup=False,
        immediately_check=True,
        operations_module_name=None,
        operations_module_filename=None,
        permit_operations_module_load_failure=False,
        operations_module_specific=None,
        allow_skip=False,
        skip_check_exclusions=None,
        permit_backup_failure=False,
        permit_backup_safety_failure=False,
        permit_max_num_backups_adjustment_for_safety_failure=False,
        min_num_backups_after_adjustment_for_safety_failure=3,
        permit_bad_backup_delete_failure=False,
        permit_old_backup_delete_failure=False,
        logger=None
    ):
        self.__name = name
        self.__src = pathlib.Path(src) if src is not None else None
        self.__dest_dir = pathlib.Path(dest_dir) if dest_dir is not None else None
        self.__immediately_backup = immediately_backup
        self.__immediately_check = immediately_check
        self.__backup_time = backup_time
        self.__max_num_backups = max_num_backups
        self.__max_backup_directory_size = max_backup_directory_size
        self.__backup_consistency_failure_retry_time = backup_consistency_failure_retry_time
        self.__backup_safety_failure_retry_time = backup_safety_failure_retry_time
        self.__active = False
        self.__timer = None
        self.__last_timestamp = float("-inf")
        self.__allow_skip = allow_skip
        self.__skip_check_exclusions = skip_check_exclusions
        self.__permit_backup_failure = permit_backup_failure
        self.__permit_backup_safety_failure = permit_backup_safety_failure
        self.__permit_max_num_backups_adjustment_for_safety_failure = permit_max_num_backups_adjustment_for_safety_failure
        self.__min_num_backups_after_adjustment_for_safety_failure = max(1, min_num_backups_after_adjustment_for_safety_failure)
        self.__permit_bad_backup_delete_failure = permit_bad_backup_delete_failure
        self.__permit_old_backup_delete_failure = permit_old_backup_delete_failure

        self.__status = sc.SETTING_UP
        self.__exit_code = ec.NOT_SET

        self.__max_num_backups_adjustment_for_safety_failure_made = False

        self.__backup_details = BackupDetails()

        try:
            # Make sure the logger (whether given or created here) has the expected logger types
            self.__required_logger_types = ["info", "warning", "error", "debug", "timer", "operation", "operation_debug", "interaction", "backup", "MESSAGE"]
            self.__logger = logger
            if self.__logger is None:
                self.__logger = lg.Logger(
                    types=None,
                    printer=lg.Logger.default_print,
                    do_timestamp=True,
                    do_type=True,
                    do_location=True,
                    do_short_location=False,
                    do_thread_name=True,
                    do_type_missing_indicator=True,
                    do_strict_types=False
                )
            self.__logger.add_all_types(self.__required_logger_types)
        except Exception as e:
            self.__exit_code = ec.LOGGER_SETUP_FAILURE
            return

        # Load operations module
        if not self.__load_operations_module(self, operations_module_name, operations_module_filename):
            # Something went wrong (an exit code should have already been set)
            return

        # Check if the max_num_backups and current number of backups are in agreement
        # Helps ensure safety checks and consequent adjustments are valid
        if self.source_and_dest_exist():
            deletion_result = self.delete_old_backups()
            if deletion_result.is_success():
                self.__logger.info(f"Deleted {deletion_result.get_num()} backup{sut.add_s(deletion_result.get_num())} at setup")
            else:
                # Don't permit this failure, even if settings permit deletion failures
                self.__logger.error(f"Failed to delete excess backups at setup (successfully deleted {deletion_result.get_num()})")
                self.__exit_code = ec.DELETE_OLD_BACKUP_FAILURE
                return

        self.__status = sc.SETUP_COMPLETE


    @staticmethod
    def from_settings_dict(settings, logger=None, name=None):
        checked_logger = logger
        if isinstance(logger, dict):
            checked_logger = Logger.from_settings_dict(logger)
        elif isinstance(logger, str):
            checked_logger = Logger.from_settings_file(logger)

        return BackupManager(
            src=settings["src"],
            dest_dir=settings["dest_dir"],
            name=name,
            max_num_backups=settings["max_num_backups"],
            max_backup_directory_size=settings["max_backup_directory_size"],
            backup_time=settings["time"],
            backup_consistency_failure_retry_time=settings["consistency_failure_retry_time"],
            backup_safety_failure_retry_time=settings["safety_failure_retry_time"],
            immediately_backup=settings["immediately_backup"],
            immediately_check=settings["immediately_check"],
            operations_module_name=settings["operations_module_name"],
            operations_module_filename=settings["operations_module_filename"],
            permit_operations_module_load_failure=settings["permit_operations_module_load_failure"],
            operations_module_specific=settings["operations_module_specific"],
            allow_skip=settings["allow_skip"],
            skip_check_exclusions=settings["skip_check_exclusions"],
            permit_backup_failure=settings["permit_backup_failure"],
            permit_backup_safety_failure=settings["permit_backup_safety_failure"],
            permit_max_num_backups_adjustment_for_safety_failure=settings["permit_max_num_backups_adjustment_for_safety_failure"],
            min_num_backups_after_adjustment_for_safety_failure=settings["min_num_backups_after_adjustment_for_safety_failure"],
            permit_bad_backup_delete_failure=settings["permit_bad_backup_delete_failure"],
            permit_old_backup_delete_failure=settings["permit_old_backup_delete_failure"],
            logger=logger
        )


    def __load_operations_module(self, operations_module_name, operations_module_filename):
        try:
            spec = importlib.util.spec_from_file_location(operations_module_name, operations_module_filename)
            operations_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(operations_module)

            # Check that there's one top-level class in the module
            classes = {name: obj for name, obj in inspect.getmembers(operations_module) if obj.__module__ == operations_module.__name__}
            if len(classes) != 1:
                self.__logger.warning("Operations module must have exactly one top-level class")
                raise Exception()

            self.__operations = list(classes.values())[0]()
            self.__logger.info(f"Loaded operatons package \"{operations_module_name}\" (class: {list(classes.keys())[0]}) from: {operations_module_filename}")
        except Exception as e:
            operations_provided = operations_module_name is not None or operations_module_filename is not None

            # If operations were provided but we still caught an exception, log problem
            if operations_provided:
                self.__logger.warning(f"Could not import operations module \"{operations_module_name}\" from: {operations_module_filename}")
                self.__logger.warning(f"Caught: {e}")
            
            # If we weren't provided operations or there was a failure that we are permitted to proceed with, use default
            if (not operations_provided) or permit_operations_module_load_failure:
                self.__logger.warning(f"Using default local operations{" instead" if operations_provided else ""}")
                self.__operations = DefaultOperations()
            else:
                self.__exit_code = ec.OPERATION_LOADING_FAILURE
                return False
        
        # Check that all methods are concretely defined
        if len(self.__operations.__abstractmethods__) > 0:
            missing_functions = ", ".join(sorted(self.__operations.__abstractmethods__))
            self.__logger.error(f"Loaded operations class is still abstract (missing implementations: {missing_functions})")
            self.__exit_code = ec.OPERATION_LOADING_FAILURE
            return False

        self.__operations.add_logger_func(self.__logger.operation)
        self.__operations.add_logger_func(self.__logger.operation_debug)

        # Set operations settings
        if isinstance(operations_module_specific, dict) and len(operations_module_specific) > 0:
            self.__operations.set_settings_dict(operations_module_specific)
        elif isinstance(operations_module_specific, str) and len(operations_module_specific) > 0:
            self.__operations.set_settings_filename(operations_module_specific)
        else:
            self.__operations.set_settings_default()

        self.__operations.do_operations_setup()

        return True


    def get_logger(self):
        return self.__logger


    def get_required_logger_types():
        return self.__required_logger_types.copy()


    def is_active(self):
        return self.__active


    def get_status(self):
        return self.__status


    def get_exit_code(self):
        return self.__exit_code


    def get_name(self):
        return self.__name


    def add_message(self, string):
        self.__logger.MESSAGE(string)


    def source_exists(self):
        return self.__operations.src_exists(self.__src)


    def dest_exists(self):
        return self.__operations.dest_exists(self.__dest_dir)


    def source_and_dest_exist(self):
        return self.source_exists() and self.dest_exists()


    def get_source_mod_time(self, log_timestamps_after=None):
        return self.__operations.get_src_mod_time(self.__src, self.__skip_check_exclusions, log_timestamps_after)


    def delete_old_backups(self):
        num_deletions = 0
        while True:
            self.__status = sc.DELETING_OLD_BACKUPS
            backup_paths = self.__operations.get_backup_paths(self.__src, self.__dest_dir)
            if len(backup_paths) <= self.__max_num_backups:
                return DeletionResult(num_deletions, True)  # No deletions were needed this iteration, so the job is done
            earliest_backup = self.__operations.get_relevant_backup_paths(self.__src, backup_paths, self.__dest_dir).first
            self.__logger.info(f"Deleting \"{earliest_backup}\" as it is the oldest backup")
            if not self.__operations.delete_dest(earliest_backup):
                self.__logger.error(f"Could not delete \"{earliest_backup}\"")
                return DeletionResult(num_deletions, False)
            else:
                num_deletions += 1
                self.__logger.info(f"Deleted \"{earliest_backup}\" successfully")
                self.add_message(f"Deleted \"{sut.shorten_string(str(earliest_backup), 15, False, True)}\" successfully")


    def __set_timer(self, seconds, callback, args=None, kargs=None):
        timer = threading.Timer(seconds, callback, args, kargs)
        timer.name = f"{self.get_name() if self.get_name() is not None else 'manager'}-timer"
        self.__timer = timer
        return timer


    def __set_consistency_failure_retry_timer(self):
        self.__logger.timer(f"Trying again in {self.__backup_consistency_failure_retry_time} seconds")
        self.add_message(f"Trying again in {self.__backup_consistency_failure_retry_time} seconds")
        self.__status = sc.WAITING_FOR_RETRY
        self.__set_timer(self.__backup_consistency_failure_retry_time, self.__timer_callback)


    def __set_safety_failure_retry_timer(self):
        self.__logger.timer(f"Trying again in {self.__backup_safety_failure_retry_time} seconds")
        self.add_message(f"Trying again in {self.__backup_safety_failure_retry_time} seconds")
        self.__status = sc.WAITING_FOR_RETRY
        self.__set_timer(self.__backup_safety_failure_retry_time, self.__timer_callback)


    def __start_timer(self):
        self.__logger.timer(f"Starting timer")
        self.__timer.start()


    def toggle_state(self, is_user_interaction=True, set_success_exit_code=True):
        if self.__src is None or self.__dest_dir is None:
            self.__logger.warning("Cannot start timer without a source and a destination")
            return
        if not self.is_active():
            # Asking to start a timer
            self.__logger.interaction("Starting timer")
            if not self.source_exists():
                self.__logger.error(f"Source \"{self.__src}\" does not exist")
                self.add_message("Missing source")
                self.__status = sc.ERROR
                self.__exit_code =  ec.MISSING_SOURCE
                return
            if not self.dest_exists():
                self.__logger.error(f"Destination \"{self.__dest_dir}\" does not exist")
                self.add_message("Missing destination")
                self.__status = sc.ERROR
                self.__exit_code =  ec.MISSING_DEST
                return
            self.__status = sc.WAITING_FOR_TIMER
            immediate_call = self.__immediately_backup or self.__immediately_check
            self.__set_timer(0 if immediate_call else self.__backup_time, self.__timer_callback)
            self.__start_timer()
        else:
            # Asking to stop a timer
            if is_user_interaction:
                self.__logger.interaction("Stopping timer")
            if set_success_exit_code:
                self.__exit_code = ec.CLEAN
            self.__status = sc.INACTIVE
            self.__timer.cancel()
        self.__active = not self.is_active()


    def __timer_callback(self):
        try:
            self.__timer_callback_work()
            self.__operations.final(self.__backup_details)
            if self.__exit_code in [ec.NOT_SET]:
                self.__start_timer()  # Start next timer (which should have been set in __timer_callback_work)
            else:
                self.__logger.warning(f"Not starting timer (exit code: {self.__exit_code.name})")
        except Exception as e:
            # Exceptions should be caught so that clean up can happen (and then re-raised)
            self.__operations.shutdown(self.__backup_details, self.__exit_code)
            raise e
        else:
            if self.__exit_code not in [ec.NOT_SET]:
                self.__logger.error("Timer finished with an irrecoverable exit code")

                # If we exit, always run this
                self.__operations.shutdown(self.__backup_details, self.__exit_code)

                # Try to cleanly stop the backup process (without overriding the exit code)
                if self.__active:
                    self.toggle_state(False, False)


    def __timer_callback_work(self):
        self.__logger.timer("Timer complete")
        if not self.source_exists():
            self.__logger.error(f"Source \"{self.__src}\" does not exist")
            self.add_message("Missing source")
            self.__exit_code = ec.MISSING_SOURCE
            return
        if not self.dest_exists():
            self.__logger.error(f"Destination \"{self.__dest_dir}\" does not exist")
            self.add_message("Missing destination")
            self.__exit_code = ec.MISSING_DEST
            return
        backup_paths = self.__operations.get_backup_paths(self.__src, self.__dest_dir)
        relevant_backup_paths = self.__operations.get_relevant_backup_paths(self.__src, backup_paths, self.__dest_dir)
        destination = relevant_backup_paths.next
        dest = sut.shorten_string(str(destination), 15, False, True)

        # Log potentially important details
        if self.__max_num_backups_adjustment_for_safety_failure_made:
            self.__logger.warning(f"A failed safety check has changed the maximum number of backups to {self.__max_num_backups}")

        # Check if the timestamp should be changed on first run
        if self.__last_timestamp == float("-inf") and not self.__immediately_backup and relevant_backup_paths.last is not None:
            self.__last_timestamp = self.__operations.get_last_backup_mod_time(relevant_backup_paths.last, self.__skip_check_exclusions)

        self.__backup_details = BackupDetails()  # Create new BackupDetails for this backup cycle
        self.__backup_details.src = self.__src
        self.__backup_details.dest = destination
        self.__backup_details.last_mod_timestamp = self.__last_timestamp
        self.__backup_details.init_mod_timestamp = self.get_source_mod_time(self.__backup_details.last_mod_timestamp)

        self.__operations.setup(self.__backup_details)

        backup_result = False
        backup_skipped = False
        backup_aborted = False
        backup_safety_failed = False
        start_timestamp = None
        backup_duration = None
        end_timestamp = None

        will_skip_backup = self.__allow_skip and (not self.__operations.check_need(self.__backup_details))
        safety_result = self.__operations.check_safety(self.__backup_details, self.__dest_dir, self.__max_backup_directory_size)
        will_abort_backup = not safety_result.is_safe()
        if (not will_skip_backup) and (not will_abort_backup):
            # Backup the file to a backup
            self.__operations.conditional_setup(self.__backup_details)
            self.__logger.backup(f"Backing up \"{self.__src}\" to \"{destination}\"")
            self.add_message(f"Starting to back up to \"{dest}\"")
            self.__status = sc.BACKING_UP
            start_timestamp = self.get_source_mod_time()
            self.__last_timestamp = start_timestamp
            start_time = time.time()
            backup_result = self.__operations.backup(self.__src, destination)
            end_time = time.time()
            backup_duration = round(end_time - start_time, 2)
            end_timestamp = self.get_source_mod_time()
            self.__logger.backup("Backup complete")
            self.add_message("Backup complete")
            self.__status = sc.BACKUP_COMPLETE

            self.__backup_details.start_time = start_time
            self.__backup_details.end_time = end_time
            self.__backup_details.start_timestamp = start_timestamp
            self.__backup_details.end_timestamp = end_timestamp
            self.__backup_details.last_mod_timestamp = self.__last_timestamp
            self.__backup_details.backup_result = backup_result
            self.__operations.conditional_cleanup(self.__backup_details)

        elif will_skip_backup:
            self.__logger.backup("No changes were detected (skipping)")
            self.add_message("No changes were detected")
            backup_skipped = True
        elif will_abort_backup:
            self.__logger.backup("Safety of backup could not be confirmed (aborting)")
            self.add_message("Safety of backup could not be confirmed")
            backup_safety_failed = True

        self.__backup_details.skipped = backup_skipped
        self.__operations.cleanup(self.__backup_details)

        # Prevent the timer from restarting if the user stops the backup while a file is being copied
        if not self.is_active():
            self.__logger.info("Prevented timer from restarting (backup was likely stopped during timer callback)")
            return

        # Check if the backup failed or the saftey check failed (and we didn't intend to skip)
        if ((not backup_result) or backup_safety_failed) and (not backup_skipped):
            self.__backup_details.result = False

            # The backup operation itself failed
            if not will_abort_backup:
                self.__logger.backup(f"The backup operation for \"{self.__src}\" to \"{self.__dest_dir}\" failed")
                self.add_message(f"Backup to \"{dest}\" failed (backup error)")
                self.__backup_details.code = rc.BACKUP_ERROR
                if not self.__permit_backup_failure:
                    self.toggle_state(False)
                    self.__exit_code = ec.BACKUP_FAILURE
                    return
                self.__logger.timer(f"Restarting timer after backup operation failed")
                self.add_message(f"Retrying in {self.__backup_consistency_failure_retry_time}s")
                self.__set_consistency_failure_retry_timer()
                return

            # The backup operation was aborted before commencing (the safety check failed)
            else:
                self.__logger.backup(f"The backup operation for \"{self.__src}\" to \"{self.__dest_dir}\" is not safe (reason: {safety_result.get_note()})")
                self.add_message(f"Backup to \"{dest}\" failed (backup safety failure)")
                self.__backup_details.code = rc.BACKUP_SAFETY_FAILURE
                if not self.__permit_backup_safety_failure:
                    self.toggle_state(False)
                    self.__exit_code = ec.BACKUP_SAFETY_FAILURE
                    return
                
                # Try to adjust the maximum number of backups to permit further backups
                # Failure to succeed in any step of the adjustment process should cause backups to cease
                if self.__permit_max_num_backups_adjustment_for_safety_failure:
                    # Determine how much to reduce the max number of backups by
                    new_max_num_backups = self.__operations.calculate_num_backups_possible(
                        self.__src,
                        backup_paths,
                        self.__max_num_backups,
                        self.__max_backup_directory_size
                    )
                    self.__logger.backup(f"Attempting to work around safety failure")
                    
                    # Determine if the calculated number of backups is permissible
                    if (
                        new_max_num_backups < self.__min_num_backups_after_adjustment_for_safety_failure
                        or new_max_num_backups >= self.__max_num_backups
                    ):
                        log_string = "Unable to change maximum number of backups "
                        log_string += f"(must allow for at least {self.__min_num_backups_after_adjustment_for_safety_failure} "
                        log_string += f"backup{sut.add_s(self.__min_num_backups_after_adjustment_for_safety_failure)} "
                        log_string += f"and be smaller than the current maximum of {self.__max_num_backups}, "
                        log_string += f"new value would be {new_max_num_backups})"
                        self.__logger.error(log_string)
                        self.toggle_state(False)
                        self.__exit_code = ec.SAFETY_ADJUSTMENT_FAILURE
                        return
                    
                    self.__logger.backup(f"Changing maximum number of backups from {self.__max_num_backups} to {new_max_num_backups}")
                    self.__max_num_backups = new_max_num_backups
                    self.__max_num_backups_adjustment_for_safety_failure_made = True

                    # Try to delete excess backups
                    if not self.delete_old_backups().is_success():
                        self.__logger.error("Could not delete old backups to account for adjustment")
                        self.toggle_state(False)
                        self.__exit_code = ec.DELETE_OLD_BACKUP_FAILURE
                        return

                self.__logger.timer(f"Restarting timer after backup operation safety check failed")
                self.add_message(f"Retrying in {self.__backup_safety_failure_retry_time}s")
                self.__set_safety_failure_retry_timer()

            return

        # Check if the source file has changed between the start and end of the backup
        # If it has changed, delete the potentially corrupted backup and reset the timer with a quicker timer
        if start_timestamp != end_timestamp and (not backup_skipped):
            self.__logger.warning(f"The file \"{self.__src}\" changed while being copied")
            self.add_message(f"Backup to \"{dest}\" failed (found changes in source)")
            self.__logger.backup(f"Attempting to delete the file \"{destination}\" to avoid possible corruption")
            if not self.__operations.delete_dest(destination):
                self.__logger.error(f"Could not delete \"{destination}\"")
                self.__backup_details.result = False
                self.__backup_details.code = rc.CANNOT_DELETE_BAD_BACKUP
                if not self.__permit_bad_backup_delete_failure:
                    self.__logger.error(f"Cancelling backup since bad backup could not be deleted")
                    self.toggle_state(False)
                    self.__exit_code = ec.DELETE_BAD_BACKUP_FAILURE
                    return
            else:
                self.__logger.backup(f"Successfully deleted \"{destination}\"")
            self.__backup_details.result = False
            self.__backup_details.code = rc.SOURCE_CHANGE
            self.__logger.timer(f"Restarting timer after failed backup ({backup_duration} seconds)")
            self.__set_consistency_failure_retry_timer()
            return

        # If the file was successfully copied or skipped, restart the timer
        if not backup_skipped:
            self.__logger.backup(f"The target \"{self.__src}\" has been copied to \"{destination}\" ({backup_duration} seconds)")
            self.add_message(f"Backup to \"{dest}\" successful ({backup_duration} seconds)")

            # Check if an older backup needs to be deleted
            if num_deletions := self.delete_old_backups().get_num() < 0:
                self.__backup_details.result = False
                self.__backup_details.code = rc.CANNOT_DELETE_OLD_BACKUP
                self.__logger.warning(f"Deleted {(-1) * num_deletions} before failure")
                if not self.__permit_old_backup_delete_failure:
                    self.__logger.error(f"Cancelling backup since old backups could not be cleared")
                    self.toggle_state(False)
                    self.__exit_code = ec.DELETE_OLD_BACKUP_FAILURE
                    return
                else:
                    self.__logger.warning(f"Deletion failure permitted")

        self.__backup_details.result = True
        self.__backup_details.code = rc.SUCCESS
        self.__logger.timer(f"Restarting timer after backup ({self.__backup_time} seconds)")
        self.__status = sc.WAITING_FOR_TIMER
        self.__set_timer(self.__backup_time, self.__timer_callback)


    def start_backup(self):
        self.__logger.info(f"Initiating backups via \"{self.get_name()}\"")
        if self.is_active():
            return False
        self.toggle_state(True)  # start backups
        return True


    def stop_backup(self):
        self.__logger.info(f"Stopping backups for \"{self.get_name()}\"")
        if not self.is_active():
            return False
        self.toggle_state(False)  # stop backups

        self.__logger.info("Waiting for outstanding operations to finish")
        if self.__timer is not None:
            self.__timer.join()  # wait for any outstanding timer-related operations

        self.__logger.info("Backups terminated")
        return True


    @staticmethod
    def run(settings, logger=None, name=None):
        backupManager = BackupManager.from_settings_dict(settings, logger, name)
        if backupManager.get_status() == sc.SETTING_UP:
            lg.Logger.log(f"Could not complete setup (exit code: {backupManager.get_exit_code().name})", logger)
            return
        backupManager.start_backup()
        try:
            while backupManager.is_active():
                time.sleep(1)  # sleep to prevent high CPU usage
        except KeyboardInterrupt as e:
            backupManager.get_logger().info("Caught interrupt... stopping backups")
            backupManager.stop_backup()
        except Exception as e:
            backupManager.get_logger().error("An unknown exception caused the manager raise an exception")
            backupManager.logger.error(str(e))
            raise e
        backupManager.get_logger().info(f"Program terminated (exit code: {backupManager.get_exit_code().name})")