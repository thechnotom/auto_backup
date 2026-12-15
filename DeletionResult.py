class DeletionResult:

    __num_successful_deletions = 0
    __success = False

    def __init__(self, num_successful_deletions, success):
        self.__num_successful_deletions = num_successful_deletions
        self.__success = success


    def get_num(self):
        return self.__num_successful_deletions


    def is_success(self):
        return self.__success