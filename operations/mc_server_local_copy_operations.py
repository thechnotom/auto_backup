from .local_copy_operations import LocalCopyOperations
from ..python_utilities.logger import Logger
from ..python_utilities.files import import_json
from ..constants import ResultCodes as rc
import subprocess
import sys
import time

class MCServerLocalCopyOperations(LocalCopyOperations):

    def set_settings_default(self):
        self._settings = import_json(fut.remove_path_leaf(__file__) + "/mc_server_local_copy_operations_settings.json")


    def do_operations_setup(self):
        super().do_operations_setup()
        self.__screen_name = self._get_setting("screen_name")
        self.__save_off_delay = self._get_setting("save_off_delay")
        self.__save_all_delay = self._get_setting("save_all_delay")
        self.__save_on_delay = self._get_setting("save_on_delay")


    def __run_screen_command(self, command):
        if "linux" not in sys.platform:
            self._log(f"Cannot execute the following screen command on \"{sys.platform}\": {command}")
            return False
        subprocess.run(["screen", "-S", self.__screen_name, "-X", "stuff", f"{command}\n"])
        return True


    def setup(self, details):
        self._log("Starting setup")
        self._log("setup: running save-off")
        self.__run_screen_command("save-off")
        self._log("setup: completed save-off")
        time.sleep(self.__save_off_delay)
        self._log("setup: running save-all flush")
        self.__run_screen_command("save-all flush")
        self._log("setup: completed save-all flush")
        time.sleep(self.__save_all_delay)
        self._log("Completed setup")


    def conditional_setup(self, details):
        self._log("No conditional_setup steps")


    def conditional_cleanup(self, details):
        self._log("No conditional_cleanup steps")


    def cleanup(self, details):
        self._log("Starting cleanup")
        self._log("cleanup: running save-on")
        self.__run_screen_command("save-on")
        self._log("cleanup: completed save-on")
        time.sleep(self.__save_on_delay)
        self._log("Completed cleanup")


    def final(self, details):
        self._log("Starting final")
        if details.code == rc.SUCCESS:
            if details.skipped:
                self.__run_screen_command("say Backup skipped (no changes found)")
            else:
                self.__run_screen_command("say Backup successful")

        elif details.code == rc.BACKUP_ERROR:
            self.__run_screen_command("say There was an error copying the backup")

        elif details.code == rc.SOURCE_CHANGE:
            self.__run_screen_command("say The source changed while being backed up")

        elif details.code == rc.CANNOT_DELETE_BAD_BACKUP or details.code == rc.CANNOT_DELETE_OLD_BACKUP:
            self.__run_screen_command("say Old/bad backup deletion failed")

        else:
            self.__run_screen_command("say Unknown result")
        
        if details.code != rc.SUCCESS:
            self._log(f"Unsuccessful return code: {str(details.code)}", self.LoggerLevel.INFO)
        self._log("Completed final")


    @staticmethod
    def shutdown(details, exit_code):
        self._log("Starting showndown")
        self.__run_screen_command(f"say Backups are shutting down (exit code: {exit_code.name})")
        self.__run_screen_command("save-on")
        self.__run_screen_command("say Backups have shut down")
        self._log(f"Shutting down with exit code {exit_code.name}")
        self._log(f"Completed shutdown")