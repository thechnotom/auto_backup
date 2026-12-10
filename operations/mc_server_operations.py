from .local_operations import Operations as DefaultOps
from ..python_utilities.logger import Logger
from ..python_utilities.files import import_json
from .constants import ResultCodes as rc
import subprocess
import sys
import time

class Operations(DefaultOps):

    @staticmethod
    def set_settings_default():
        Operations._settings = import_json(fut.remove_path_leaf(__file__) + "/mc_server_operations_settings.json")


    @staticmethod
    def do_operations_setup():
        Operations.__screen_name = Operations._get_setting("screen_name")


    @staticmethod
    def __run_screen_command(command):
        if "linux" not in sys.platform:
            Operations._log(f"Cannot execute the following screen command on \"{sys.platform}\": {command}")
            return False
        subprocess.run(["screen", "-S", Operations.__screen_name, "-X", "stuff", f"{command}\n"])
        return True


    @staticmethod
    def setup(details):
        Operations._log("Starting setup")
        Operations._log("setup: running save-off")
        Operations.__run_screen_command("save-off")
        Operations._log("setup: completed save-off")
        time.sleep(Operations._settings["save_off_delay"])
        Operations._log("setup: running save-all")
        Operations.__run_screen_command("save-all")
        Operations._log("setup: completed save-all")
        time.sleep(Operations._settings["save_all_delay"])
        Operations._log("Completed setup")


    @staticmethod
    def conditional_setup(details):
        Operations._log("No conditional_setup steps")


    @staticmethod
    def conditional_cleanup(details):
        Operations._log("No conditional_cleanup steps")


    @staticmethod
    def cleanup(details):
        Operations._log("Starting cleanup")
        Operations._log("cleanup: running save-on")
        Operations.__run_screen_command("save-on")
        Operations._log("cleanup: completed save-on")
        time.sleep(Operations._settings["save_on_delay"])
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
            Operations.__run_screen_command("say There was an error copying the backup (backups have halted)")

        elif details.code == rc.SOURCE_CHANGE:
            Operations.__run_screen_command("say The source changed while being backed up (retrying)")

        elif details.code == rc.CANNOT_DELETE_BAD_BACKUP or details.code == rc.CANNOT_DELETE_OLD_BACKUP:
            Operations.__run_screen_command("say Old/bad backup deletion failed (backups have halted)")

        else:
            Operations.__run_screen_command("say Unknown result")
        
        if details.code != rc.SUCCESS:
            Operations._log(Operations.LoggerNames.INFO, str(details))
        Operations._log("Completed final")