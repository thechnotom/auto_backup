from .local_copy_operations import LocalCopyOperations
from ..python_utilities.logger import Logger
from ..python_utilities.files import import_json
from ..constants import ResultCodes as rc
import subprocess
import sys
import time

class MCServerLocalCopyOperations(LocalCopyOperations):

    @classmethod
    def set_settings_default(cls):
        cls._settings = import_json(fut.remove_path_leaf(__file__) + "/mc_server_local_copy_operations_settings.json")


    @classmethod
    def do_operations_setup(cls):
        super().do_operations_setup()
        cls.__screen_name = cls._get_setting("screen_name")
        cls.__save_off_delay = cls._get_setting("save_off_delay")
        cls.__save_all_delay = cls._get_setting("save_all_delay")
        cls.__save_on_delay = cls._get_setting("save_on_delay")


    @classmethod
    def __run_screen_command(cls, command):
        if "linux" not in sys.platform:
            Operations._log(f"Cannot execute the following screen command on \"{sys.platform}\": {command}")
            return False
        subprocess.run(["screen", "-S", cls.__screen_name, "-X", "stuff", f"{command}\n"])
        return True


    @classmethod
    def setup(cls, details):
        Operations._log("Starting setup")
        Operations._log("setup: running save-off")
        Operations.__run_screen_command("save-off")
        Operations._log("setup: completed save-off")
        time.sleep(cls.__save_off_delay)
        Operations._log("setup: running save-all flush")
        Operations.__run_screen_command("save-all flush")
        Operations._log("setup: completed save-all flush")
        time.sleep(cls.__save_all_delay)
        Operations._log("Completed setup")


    @staticmethod
    def conditional_setup(details):
        Operations._log("No conditional_setup steps")


    @staticmethod
    def conditional_cleanup(details):
        Operations._log("No conditional_cleanup steps")


    @classmethod
    def cleanup(cls, details):
        Operations._log("Starting cleanup")
        Operations._log("cleanup: running save-on")
        Operations.__run_screen_command("save-on")
        Operations._log("cleanup: completed save-on")
        time.sleep(cls.__save_on_delay)
        Operations._log("Completed cleanup")


    @staticmethod
    def final(details):
        Operations._log("Starting final")
        if details.code == rc.SUCCESS:
            if details.skipped:
                Operations.__run_screen_command("say Backup skipped (no changes found)")
            else:
                Operations.__run_screen_command("say Backup successful")

        elif details.code == rc.COPY_ERROR:
            Operations.__run_screen_command("say There was an error copying the backup")

        elif details.code == rc.SOURCE_CHANGE:
            Operations.__run_screen_command("say The source changed while being backed up")

        elif details.code == rc.CANNOT_DELETE_BAD_BACKUP or details.code == rc.CANNOT_DELETE_OLD_BACKUP:
            Operations.__run_screen_command("say Old/bad backup deletion failed")

        else:
            Operations.__run_screen_command("say Unknown result")
        
        if details.code != rc.SUCCESS:
            Operations._log(f"Unsuccessful return code: {str(details.code)}", Operations.LoggerLevel.INFO)
        Operations._log("Completed final")


    @staticmethod
    def shutdown(details, exit_code):
        Operations._log("Starting showndown")
        Operations.__run_screen_command(f"say Backups are shutting down (exit code: {exit_code.name})")
        Operations.__run_screen_command("save-on")
        Operations.__run_screen_command("say Backups have shut down")
        Operations._log(f"Shutting down with exit code {exit_code.name}")
        Operations._log(f"Completed shutdown")